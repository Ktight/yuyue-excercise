from datetime import timedelta
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import shutil
from uuid import uuid4

import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from infrastructure.storage import LocalFileStorage

from application.commands.v2_scheduling import create_booking, record_attendance
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import Attendance
from apps.training.models import ClassRecord, ClassTemplate
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"
POSES = {
    "warmup": [{"name": "呼吸", "duration": 5, "notes": "", "variations": "", "assists": ""}],
    "main": [{"name": "战士二式", "duration": 8, "notes": "屈膝", "variations": "", "assists": "砖"}],
    "cooldown": [],
}


def _client(account):
    client = APIClient()
    token = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json").json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _attended_fixture():
    company, store, admin, trainer, student_account, student, entitlement, schedule = v2_fixture(capacity=3, balance=3)
    booking = create_booking(actor_account_id=student_account.id, schedule_id=schedule.id, student_id=student.id)
    attendance = record_attendance(
        actor_account_id=trainer.id, booking_id=booking.id,
        status=Attendance.Status.PRESENT, clock=lambda: schedule.starts_at,
    )
    now = timezone.now()
    schedule.starts_at = now - timedelta(minutes=15)
    schedule.ends_at = now + timedelta(minutes=45)
    schedule.save(update_fields=["starts_at", "ends_at"])
    return company, store, admin, trainer, student_account, student, entitlement, schedule, attendance


def test_record_creation_deep_copies_template_and_student_only_sees_completed():
    company, _, admin, trainer, student_account, student, _, schedule, attendance = _attended_fixture()
    template = ClassTemplate.objects.create(
        company=company, creator=trainer, name="核心稳定", scope=ClassTemplate.Scope.PERSONAL,
        pose_sequence=POSES, notes_template="公共评语",
    )
    response = _client(trainer).post("/api/class-records/", {
        "attendance_id": attendance.id, "source_template_id": template.id,
        "theme": "核心训练", "completion_rating": 4,
    }, format="json")

    assert response.status_code == 201
    assert response.json()["student_id"] == str(student.id)
    assert response.json()["attendance_status"] == "present"
    assert response.json()["trainer_notes"] == "公共评语"
    assert response.json()["pose_sequence"] == POSES
    record_id = response.json()["id"]
    record_poses = deepcopy(POSES)
    template.pose_sequence["main"][0]["name"] = "已修改模板"
    template.save(update_fields=["pose_sequence"])
    assert ClassRecord.objects.get(id=record_id).pose_sequence == record_poses

    assert _client(student_account).get("/api/class-records/").json()["results"] == []
    completed = _client(trainer).patch(
        f"/api/class-records/{record_id}/", {"status": "completed"}, format="json",
    )
    assert completed.status_code == 200
    assert _client(student_account).get(f"/api/class-records/{record_id}/").status_code == 200
    assert _client(admin).get("/api/class-records/", {"schedule_id": schedule.id}).status_code == 200
    rollback = _client(trainer).patch(
        f"/api/class-records/{record_id}/", {"status": "draft"}, format="json",
    )
    assert rollback.status_code == 409

    correction = _client(trainer).post(
        f"/api/attendance/{attendance.id}/correct/",
        {"status": "leave", "reason": "不应绕过档案约束"}, format="json",
    )
    assert correction.status_code == 409
    assert correction.json()["error"]["code"] == "attendance_has_class_record"


def test_batch_is_all_or_nothing_and_applies_student_overrides():
    company, store, _, trainer, _, first, _, schedule, first_attendance = _attended_fixture()
    second_account = UserAccount.objects.create_user(
        mobile="13810000009", password=PASSWORD, name="第二学员",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    second = StudentProfile.objects.create(company=company, account=second_account, home_store=store)
    MembershipEntitlement.objects.create(
        company=company, student=second, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=timezone.localdate(), expires_on=timezone.localdate() + timedelta(days=30), balance=2,
    )
    booking = create_booking(
        actor_account_id=second_account.id, schedule_id=schedule.id, student_id=second.id,
        clock=lambda: schedule.starts_at - timedelta(hours=1),
    )
    second_attendance = record_attendance(
        actor_account_id=trainer.id, booking_id=booking.id,
        status=Attendance.Status.LATE, clock=lambda: schedule.starts_at + timedelta(minutes=20),
    )
    payload = {
        "schedule_id": schedule.id,
        "common_data": {"theme": "团课", "pose_sequence": POSES, "trainer_notes": "公共"},
        "student_overrides": {str(second.id): {"completion_rating": 3, "trainer_notes": "个人"}},
    }
    invalid = {
        **payload,
        "student_overrides": {str(second.id): {"completion_rating": 9}},
    }
    rejected = _client(trainer).post("/api/class-records/batch/", invalid, format="json")
    assert rejected.status_code == 400
    assert ClassRecord.objects.count() == 0

    typo = {
        **payload,
        "common_data": {**payload["common_data"], "trainer_note": "拼错字段"},
    }
    rejected_typo = _client(trainer).post("/api/class-records/batch/", typo, format="json")
    assert rejected_typo.status_code == 400
    assert ClassRecord.objects.count() == 0

    accepted = _client(trainer).post("/api/class-records/batch/", payload, format="json")
    assert accepted.status_code == 201
    assert len(accepted.json()["results"]) == 2
    assert ClassRecord.objects.get(student=second).trainer_notes == "个人"
    assert ClassRecord.objects.get(student=second).completion_rating == 3
    assert ClassRecord.objects.get(student=first).trainer_notes == "公共"

    assert _client(trainer).get("/api/class-records/?student_id=not-an-id").status_code == 400
    assert _client(trainer).get("/api/class-records/?status=unknown").status_code == 400


def test_eight_person_class_batch_creates_independently_editable_records():
    company, store, _, trainer, first_account, first, _, schedule = v2_fixture(
        capacity=8, balance=2
    )
    participants = [(first_account, first)]
    for index in range(7):
        account = UserAccount.objects.create_user(
            mobile=f"138100001{index:02d}",
            password=PASSWORD,
            name=f"八人团课学员{index + 2}",
            platform_role=UserAccount.PlatformRole.STUDENT,
            company=company,
            primary_store=store,
        )
        student = StudentProfile.objects.create(
            company=company, account=account, home_store=store
        )
        MembershipEntitlement.objects.create(
            company=company,
            student=student,
            kind=MembershipEntitlement.Kind.COUNT,
            starts_on=timezone.localdate(),
            expires_on=timezone.localdate() + timedelta(days=30),
            balance=2,
        )
        participants.append((account, student))

    for index, (account, student) in enumerate(participants):
        booking = create_booking(
            actor_account_id=account.id,
            schedule_id=schedule.id,
            student_id=student.id,
        )
        record_attendance(
            actor_account_id=trainer.id,
            booking_id=booking.id,
            status=(Attendance.Status.PRESENT if index % 2 == 0 else Attendance.Status.LATE),
            clock=lambda: schedule.starts_at,
        )

    now = timezone.now()
    schedule.starts_at = now - timedelta(minutes=15)
    schedule.ends_at = now + timedelta(minutes=45)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])
    overrides = {
        str(student.id): {
            "completion_rating": index % 5 + 1,
            "trainer_notes": f"个性化记录-{index + 1}",
        }
        for index, (_, student) in enumerate(participants)
    }

    response = _client(trainer).post(
        "/api/class-records/batch/",
        {
            "schedule_id": schedule.id,
            "common_data": {"theme": "八人团课", "pose_sequence": POSES},
            "student_overrides": overrides,
        },
        format="json",
    )

    assert response.status_code == 201
    assert len(response.json()["results"]) == 8
    records = ClassRecord.objects.filter(schedule=schedule)
    assert records.count() == 8
    assert {
        record.student_id: (record.completion_rating, record.trainer_notes)
        for record in records
    } == {
        student.id: (index % 5 + 1, f"个性化记录-{index + 1}")
        for index, (_, student) in enumerate(participants)
    }


def test_template_scope_permissions_and_history_safe_delete():
    company, _, admin, trainer, _, _, _, _, _ = _attended_fixture()
    personal = _client(trainer).post("/api/class-templates/", {
        "name": "个人模板", "scope": "personal", "pose_sequence": POSES,
    }, format="json")
    shared = _client(admin).post("/api/class-templates/", {
        "name": "共享模板", "scope": "company_shared", "pose_sequence": POSES,
    }, format="json")
    forbidden = _client(trainer).post("/api/class-templates/", {
        "name": "越权共享", "scope": "company_shared", "pose_sequence": POSES,
    }, format="json")

    assert personal.status_code == 201
    assert shared.status_code == 201
    assert forbidden.status_code == 403
    visible = _client(trainer).get("/api/class-templates/").json()["results"]
    assert {item["name"] for item in visible} == {"个人模板", "共享模板"}
    assert _client(trainer).delete(f"/api/class-templates/{personal.json()['id']}/").status_code == 409
    assert _client(trainer).patch(
        f"/api/class-templates/{personal.json()['id']}/", {"status": "disabled"}, format="json",
    ).status_code == 200
    assert _client(trainer).delete(f"/api/class-templates/{personal.json()['id']}/").status_code == 204


@pytest.fixture
def local_class_media(monkeypatch):
    import interfaces.api.v2.media_views as media_views

    config = replace(media_views.settings.MEDIA_STORAGE, enabled=False)
    root = Path("D:/newyoga/.scratch/test-class-media") / uuid4().hex
    root.mkdir(parents=True)
    storage = LocalFileStorage(
        root, max_file_bytes=10 * 1024 * 1024,
        max_ttl_seconds=config.get_url_ttl_seconds,
    )
    monkeypatch.setattr(media_views.settings, "MEDIA_STORAGE", config)
    monkeypatch.setattr(media_views.settings, "DEBUG", True)
    monkeypatch.setattr(media_views, "_local_storage", lambda: storage)
    yield storage
    shutil.rmtree(root)


@pytest.mark.django_db(transaction=True)
def test_private_class_media_image_and_video_upload_access_update_and_delete(local_class_media):
    _, _, _, trainer, student_account, _, _, _, attendance = _attended_fixture()
    created = _client(trainer).post("/api/class-records/", {
        "attendance_id": attendance.id, "theme": "媒体课", "status": "completed",
        "pose_sequence": {"warmup": [], "main": [], "cooldown": []},
    }, format="json")
    record_id = created.json()["id"]
    image_buffer = BytesIO()
    Image.new("RGB", (16, 12), "red").save(image_buffer, format="PNG")
    image = SimpleUploadedFile("pose.png", image_buffer.getvalue(), content_type="image/png")
    uploaded_image = _client(trainer).post(
        f"/api/class-records/{record_id}/media/", {"file": image}, format="multipart",
    )
    video_bytes = (24).to_bytes(4, "big") + b"ftyp" + b"isom" + b"\x00\x00\x00\x00" + b"isom" + b"iso2"
    video = SimpleUploadedFile("clip.mp4", video_bytes, content_type="video/mp4")
    uploaded_video = _client(trainer).post(
        f"/api/class-records/{record_id}/media/", {"file": video}, format="multipart",
    )

    assert uploaded_image.status_code == 201, uploaded_image.json()
    assert uploaded_image.json()["media_type"] == "image"
    assert uploaded_image.json()["thumbnail_access_url"]
    assert uploaded_video.status_code == 201, uploaded_video.json()
    assert uploaded_video.json()["media_type"] == "video"
    assert uploaded_video.json()["thumbnail_access_url"] is None
    assert _client(student_account).get(f"/api/class-records/{record_id}/media/").status_code == 200
    content = APIClient().get(uploaded_image.json()["thumbnail_access_url"])
    assert content.status_code == 200
    assert content["Content-Type"] == "image/jpeg"
    content.close()

    media_id = uploaded_image.json()["id"]
    updated = _client(trainer).patch(
        f"/api/class-records/{record_id}/media/{media_id}/",
        {
            "caption": "肩部对齐",
            "annotations": {"version": 1, "shapes": [{"kind": "point", "x": 0.5, "y": 0.25, "label": "肩"}]},
            "sort_order": 3,
        }, format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["caption"] == "肩部对齐"
    assert _client(trainer).delete(f"/api/class-records/{record_id}/media/{media_id}/").status_code == 204
    assert len(_client(trainer).get(f"/api/class-records/{record_id}/media/").json()) == 1
