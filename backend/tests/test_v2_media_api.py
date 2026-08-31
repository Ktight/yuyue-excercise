from dataclasses import replace
from datetime import timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from application.media_storage_workflows import retry_due_media_storage_operations
from application.ports import StorageUnavailableError
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.training.models import MediaReference, MediaStorageOperation
from apps.venues.models import Company, Store
from infrastructure.storage import LocalFileStorage


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _png(name="image.png"):
    output = BytesIO()
    Image.new("RGBA", (32, 24), (40, 90, 130, 180)).save(output, "PNG")
    return SimpleUploadedFile(name, output.getvalue(), content_type="image/png")


def _company(name="媒体公司"):
    today = timezone.localdate()
    return Company.objects.create(
        name=name,
        contact_name="联系人",
        contact_mobile="13800000000",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )


def _user(mobile, role, company, store=None):
    return UserAccount.objects.create_user(
        mobile=mobile,
        password=PASSWORD,
        name=role,
        platform_role=role,
        company=company,
        primary_store=store,
    )


def _client(account):
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": PASSWORD},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


def _local_media(monkeypatch, tmp_path):
    import interfaces.api.v2.media_views as media_views

    config = replace(media_views.settings.MEDIA_STORAGE, enabled=False)
    storage = LocalFileStorage(
        tmp_path,
        max_file_bytes=10 * 1024 * 1024,
        max_ttl_seconds=config.get_url_ttl_seconds,
    )
    monkeypatch.setattr(media_views, "_local_storage", lambda: storage)
    return config, storage


def _template_payload(cover):
    return {
        "name": "私有封面课程",
        "category": "private",
        "default_duration_minutes": 60,
        "default_capacity": 1,
        "difficulty": "beginner",
        "description": "私有媒体验证",
        "cover": cover,
        "count_cost": 1,
        "stored_value_cost": 8000,
        "status": "active",
    }


def test_cover_upload_generates_private_thumbnail_and_replacement_is_compensated(
    monkeypatch, tmp_path
):
    config, storage = _local_media(monkeypatch, tmp_path)
    company = _company()
    admin = _user("13839000001", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    trainer = _user("13839000002", UserAccount.PlatformRole.TRAINER, company)
    admin_client = _client(admin)

    with override_settings(MEDIA_STORAGE=config, DEBUG=True):
        first = admin_client.post(
            "/api/media/images/",
            {"file": _png("first.png"), "purpose": "course_template_cover"},
            format="multipart",
        )
        assert first.status_code == 201
        assert first.json()["access_url"].startswith("/api/media/content/?token=")
        assert first.json()["thumbnail_access_url"].startswith("/api/media/content/?token=")
        original = admin_client.get(first.json()["access_url"])
        thumbnail = admin_client.get(first.json()["thumbnail_access_url"])
        assert b"".join(original.streaming_content).startswith(b"\x89PNG")
        assert b"".join(thumbnail.streaming_content).startswith(b"\xff\xd8")

        created = admin_client.post(
            "/api/course-templates/",
            _template_payload(first.json()["reference"]),
            format="json",
        )
        assert created.status_code == 201
        first_item = MediaReference.objects.get()
        assert first_item.object_id == int(created.json()["id"])

        second = admin_client.post(
            "/api/media/images/",
            {"file": _png("second.png"), "purpose": "course_template_cover"},
            format="multipart",
        )
        changed = admin_client.patch(
            f"/api/course-templates/{created.json()['id']}/",
            {"cover": second.json()["reference"]},
            format="json",
        )
        assert changed.status_code == 200
        first_item.refresh_from_db()
        assert first_item.state == MediaReference.State.PENDING_DELETE
        assert MediaStorageOperation.objects.filter(
            media_reference=first_item,
            operation_type=MediaStorageOperation.OperationType.DELETE,
        ).count() == 2

        results = retry_due_media_storage_operations(storage=storage)
        assert [result.status for result in results] == ["completed", "completed"]
        assert not MediaReference.objects.filter(id=first_item.id).exists()

        visible = _client(trainer).get(
            "/api/media/access/",
            {"reference": second.json()["reference"]},
        )
        assert visible.status_code == 200
        assert visible.json()["thumbnail_access_url"]


def test_assessment_photo_and_avatar_bind_only_to_authorized_objects(monkeypatch, tmp_path):
    config, _ = _local_media(monkeypatch, tmp_path)
    company = _company("体测媒体公司")
    other = _company("其他媒体公司")
    store = Store.objects.create(company=company, name="媒体店", address="地址")
    trainer = _user("13839000003", UserAccount.PlatformRole.TRAINER, company, store)
    student_account = _user("13839000004", UserAccount.PlatformRole.STUDENT, company, store)
    outsider = _user("13839000005", UserAccount.PlatformRole.COMPANY_ADMIN, other)
    student = StudentProfile.objects.create(
        company=company,
        account=student_account,
        home_store=store,
        primary_trainer=trainer,
    )
    today = timezone.localdate()
    MembershipEntitlement.objects.create(
        company=company,
        student=student,
        kind="month",
        starts_on=today,
        expires_on=today + timedelta(days=30),
        balance=0,
    )

    with override_settings(MEDIA_STORAGE=config, DEBUG=True):
        trainer_client = _client(trainer)
        uploaded = trainer_client.post(
            "/api/media/images/",
            {"file": _png(), "purpose": "body_assessment"},
            format="multipart",
        )
        created = trainer_client.post(
            f"/api/students/{student.id}/assessments/",
            {"assess_date": str(today), "photos": [uploaded.json()["reference"]]},
            format="json",
        )
        assert created.status_code == 201
        assert created.json()["photos"] == [uploaded.json()["reference"]]
        assert _client(student_account).get(
            "/api/media/access/", {"reference": uploaded.json()["reference"]}
        ).status_code == 200
        assert _client(outsider).get(
            "/api/media/access/", {"reference": uploaded.json()["reference"]}
        ).status_code == 403

        avatar = _client(student_account).post(
            "/api/media/images/",
            {"file": _png("avatar.png"), "purpose": "avatar"},
            format="multipart",
        )
        patched = _client(student_account).patch(
            "/api/auth/profile/",
            {"avatar": avatar.json()["reference"]},
            format="json",
        )
        assert patched.status_code == 200
        assert patched.json()["avatar"] == avatar.json()["reference"]


class _FailSecondPut:
    def __init__(self):
        self.put_count = 0
        self.deleted = []

    def put(self, *, storage_key, stream, size, content_type):
        self.put_count += 1
        if self.put_count == 2:
            raise StorageUnavailableError(operation="put")

    def delete(self, *, storage_key):
        self.deleted.append(storage_key)

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        raise AssertionError("failed upload must not issue access URLs")


def test_partial_thumbnail_storage_failure_returns_503_and_cleanup_removes_reference(
    monkeypatch,
):
    import interfaces.api.v2.media_views as media_views

    company = _company("失败补偿公司")
    admin = _user("13839000006", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    storage = _FailSecondPut()
    monkeypatch.setattr(media_views, "_storage", lambda: storage)

    response = _client(admin).post(
        "/api/media/images/",
        {"file": _png(), "purpose": "course_template_cover"},
        format="multipart",
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "media_storage_unavailable"
    item = MediaReference.objects.get()
    assert item.state == MediaReference.State.UPLOAD_FAILED
    assert MediaStorageOperation.objects.filter(media_reference=item).count() == 2

    results = retry_due_media_storage_operations(storage=storage)
    assert [result.status for result in results] == ["completed", "completed"]
    assert len(storage.deleted) == 2
    assert not MediaReference.objects.exists()


def test_media_upload_rejects_declared_content_mismatch(monkeypatch, tmp_path):
    config, _ = _local_media(monkeypatch, tmp_path)
    company = _company("内容检测公司")
    admin = _user("13839000007", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    fake = _png()
    fake.content_type = "image/jpeg"

    with override_settings(MEDIA_STORAGE=config, DEBUG=True):
        response = _client(admin).post(
            "/api/media/images/",
            {"file": fake, "purpose": "course_template_cover"},
            format="multipart",
        )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_media_file"
    assert not MediaReference.objects.exists()


def test_uploader_can_idempotently_discard_only_an_unbound_reference(monkeypatch, tmp_path):
    config, storage = _local_media(monkeypatch, tmp_path)
    company = _company("放弃上传公司")
    admin = _user("13839000008", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    other_admin = _user("13839000009", UserAccount.PlatformRole.COMPANY_ADMIN, company)

    with override_settings(MEDIA_STORAGE=config, DEBUG=True):
        uploaded = _client(admin).post(
            "/api/media/images/",
            {"file": _png(), "purpose": "course_template_cover"},
            format="multipart",
        )
        reference = uploaded.json()["reference"]
        path = f"/api/media/images/?reference={reference}"
        assert _client(other_admin).delete(path).status_code == 403
        first = _client(admin).delete(path)
        second = _client(admin).delete(path)
        assert first.status_code == second.status_code == 204
        assert _client(admin).get(
            "/api/media/access/", {"reference": reference}
        ).status_code == 404
        assert MediaStorageOperation.objects.count() == 2
        retry_due_media_storage_operations(storage=storage)
        assert not MediaReference.objects.exists()


def test_upload_cannot_claim_an_object_binding_directly(monkeypatch, tmp_path):
    config, _ = _local_media(monkeypatch, tmp_path)
    company = _company("直接绑定拒绝公司")
    admin = _user("13839000010", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    with override_settings(MEDIA_STORAGE=config, DEBUG=True):
        response = _client(admin).post(
            "/api/media/images/",
            {
                "file": _png(),
                "purpose": "course_template_cover",
                "object_id": 99,
            },
            format="multipart",
        )
    assert response.status_code == 400
    assert response.json()["error"]["details"]["fields"]["object_id"][0]["code"] == "unknown_field"
    assert not MediaReference.objects.exists()
