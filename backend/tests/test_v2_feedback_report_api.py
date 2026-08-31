from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from application.commands.v2_class_records import create_class_record
from application.commands.v2_scheduling import create_booking, record_attendance
from application.errors import PermissionDenied
from application.media_references import get_temporary_access
from apps.accounts.models import UserAccount
from apps.feedback.models import StageReport, StudentFeedback
from apps.people.models import BodyAssessment
from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord, MediaReference, MediaStorageOperation
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"
POSES = {"warmup": [], "main": [], "cooldown": []}


def _client(account):
    client = APIClient()
    token = client.post(
        "/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _result_fixture():
    company, store, admin, trainer, student_account, student, entitlement, schedule = v2_fixture(
        capacity=2, balance=4,
    )
    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer", "updated_at"])
    booking = create_booking(
        actor_account_id=student_account.id, schedule_id=schedule.id, student_id=student.id,
    )
    attendance = record_attendance(
        actor_account_id=trainer.id, booking_id=booking.id,
        status=Attendance.Status.PRESENT, clock=lambda: schedule.starts_at,
    )
    now = timezone.now()
    schedule.starts_at = now - timedelta(hours=2)
    schedule.ends_at = now - timedelta(hours=1)
    schedule.save(update_fields=["starts_at", "ends_at"])
    record = create_class_record(
        actor_account_id=trainer.id,
        attendance_id=attendance.id,
        data={
            "theme": "阶段结果课",
            "pose_sequence": POSES,
            "trainer_notes": "核心稳定明显提升",
            "completion_rating": 4,
            "status": ClassRecord.Status.COMPLETED,
        },
    )
    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = now
    schedule.save(update_fields=["status", "completed_at", "updated_at"])
    today = timezone.localdate()
    before = BodyAssessment.objects.create(
        company=company, student=student, recorder=trainer,
        assess_date=today - timedelta(days=28), weight=60, flexibility_score=5,
    )
    after = BodyAssessment.objects.create(
        company=company, student=student, recorder=trainer,
        assess_date=today, weight=58, flexibility_score=7,
    )
    return company, store, admin, trainer, student_account, student, record, before, after


def _photo(company, student_account):
    return MediaReference.objects.create(
        company=company,
        uploaded_by=student_account,
        purpose=MediaReference.Purpose.STUDENT_FEEDBACK,
        storage_key=f"feedback/{student_account.id}/original",
        thumbnail_storage_key=f"feedback/{student_account.id}/thumbnail",
        original_filename="result.png",
        content_type="image/png",
        file_size=128,
        thumbnail_content_type="image/jpeg",
        thumbnail_file_size=64,
        state=MediaReference.State.AVAILABLE,
    )


def test_student_feedback_is_single_owner_editable_and_visible_by_frozen_scope():
    company, store, admin, trainer, student_account, student, record, _, _ = _result_fixture()
    other_trainer = UserAccount.objects.create_user(
        mobile="13852000001", password=PASSWORD, name="其他训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    photo = _photo(company, student_account)
    ClassRecord.objects.filter(id=record.id).update(status=ClassRecord.Status.DRAFT)
    incomplete = _client(student_account).post("/api/student-feedbacks/", {
        "class_record_id": record.id, "feeling": "moderate",
    }, format="json")
    assert incomplete.status_code == 409
    assert incomplete.json()["error"]["code"] == "class_record_not_completed"
    ClassRecord.objects.filter(id=record.id).update(status=ClassRecord.Status.COMPLETED)
    assert _client(trainer).post("/api/student-feedbacks/", {
        "class_record_id": record.id, "feeling": "moderate",
    }, format="json").status_code == 403
    created = _client(student_account).post("/api/student-feedbacks/", {
        "class_record_id": record.id,
        "feeling": "moderate",
        "improvement_note": "肩颈更放松",
        "comment": "节奏合适",
        "photos": [photo.reference],
    }, format="json")
    assert created.status_code == 201
    feedback_id = created.json()["id"]
    assert created.json()["student_id"] == str(student.id)
    assert created.json()["photos"] == [photo.reference]
    photo.refresh_from_db()
    assert photo.object_id == int(feedback_id)

    duplicate = _client(student_account).post("/api/student-feedbacks/", {
        "class_record_id": record.id, "feeling": "easy",
    }, format="json")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "student_feedback_exists"

    assert _client(trainer).get(
        "/api/student-feedbacks/", {"class_record_id": record.id},
    ).json()["results"][0]["id"] == feedback_id
    assert _client(admin).get(f"/api/student-feedbacks/{feedback_id}/").status_code == 200
    assert _client(other_trainer).get(f"/api/student-feedbacks/{feedback_id}/").status_code == 404
    assert _client(trainer).patch(
        f"/api/student-feedbacks/{feedback_id}/", {"comment": "不应代改"}, format="json",
    ).status_code == 403

    updated = _client(student_account).patch(
        f"/api/student-feedbacks/{feedback_id}/",
        {"feeling": "hard", "comment": "强度略高"}, format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["feeling"] == "hard"
    removed = _client(student_account).patch(
        f"/api/student-feedbacks/{feedback_id}/", {"photos": []}, format="json",
    )
    assert removed.status_code == 200 and removed.json()["photos"] == []
    photo.refresh_from_db()
    assert photo.state == MediaReference.State.PENDING_DELETE
    assert MediaStorageOperation.objects.filter(media_reference=photo).count() == 2
    assert _client(student_account).delete(f"/api/student-feedbacks/{feedback_id}/").status_code == 405


def test_feedback_media_access_inherits_feedback_object_permissions():
    company, store, admin, trainer, student_account, _, record, _, _ = _result_fixture()
    other_trainer = UserAccount.objects.create_user(
        mobile="13852000002", password=PASSWORD, name="无关训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    photo = _photo(company, student_account)
    response = _client(student_account).post("/api/student-feedbacks/", {
        "class_record_id": record.id, "feeling": "easy", "photos": [photo.reference],
    }, format="json")
    assert response.status_code == 201

    class Storage:
        def temporary_get_url(self, *, storage_key, ttl_seconds):
            return f"private://{storage_key}?ttl={ttl_seconds}"

    for actor in (student_account, trainer, admin):
        item, url = get_temporary_access(
            actor_account_id=actor.id, reference=photo.reference,
            storage=Storage(), ttl_seconds=300,
        )
        assert item.id == photo.id and url.endswith("ttl=300")
    with pytest.raises(PermissionDenied):
        get_temporary_access(
            actor_account_id=other_trainer.id, reference=photo.reference,
            storage=Storage(), ttl_seconds=300,
        )


def test_report_preview_snapshot_draft_publish_and_student_visibility_are_consistent():
    company, _, admin, trainer, student_account, student, record, before, after = _result_fixture()
    feedback = _client(student_account).post("/api/student-feedbacks/", {
        "class_record_id": record.id,
        "feeling": "moderate",
        "comment": "有效",
    }, format="json")
    assert feedback.status_code == 201
    today = timezone.localdate()
    start = today - timedelta(days=28)
    query = {"student_id": student.id, "start_date": start.isoformat(), "end_date": today.isoformat()}
    preview = _client(trainer).get("/api/stage-reports/preview/", query)
    assert preview.status_code == 200
    snapshot = preview.json()
    assert set(snapshot) == {
        "schema_version", "generated_at", "period", "total_sessions", "attendance",
        "rating_trend", "assessment_comparison", "feedback_distribution",
        "trainer_comment_summary", "student_feedback_summary",
    }
    assert snapshot["total_sessions"] == 1
    assert snapshot["attendance"] == {
        "present": 1, "late": 0, "absent": 0, "leave": 0,
        "total": 1, "attendance_rate": 100.0,
    }
    assert snapshot["rating_trend"] == [{"date": today.isoformat(), "rating": 4}]
    assert snapshot["assessment_comparison"]["before"]["id"] == str(before.id)
    assert snapshot["assessment_comparison"]["after"]["id"] == str(after.id)
    assert snapshot["feedback_distribution"] == {
        "easy": 0, "moderate": 1, "hard": 0, "total": 1,
    }
    assert snapshot["trainer_comment_summary"][0]["comment"] == "核心稳定明显提升"
    assert snapshot["student_feedback_summary"][0]["comment"] == "有效"
    empty = _client(trainer).get("/api/stage-reports/preview/", {
        "student_id": student.id,
        "start_date": (today - timedelta(days=100)).isoformat(),
        "end_date": (today - timedelta(days=90)).isoformat(),
    })
    assert empty.status_code == 200
    assert empty.json()["attendance"]["attendance_rate"] is None
    assert empty.json()["assessment_comparison"] == {"before": None, "after": None}
    assert _client(student_account).get("/api/stage-reports/preview/", query).status_code == 403
    duplicate_query = _client(trainer).get(
        f"/api/stage-reports/preview/?student_id={student.id}&student_id={student.id}"
        f"&start_date={start.isoformat()}&end_date={today.isoformat()}",
    )
    assert duplicate_query.status_code == 400

    created = _client(trainer).post("/api/stage-reports/", {
        **query,
        "trainer_comment": "阶段总结",
        "next_stage_advice": "继续核心训练",
    }, format="json")
    assert created.status_code == 201
    report_id = created.json()["id"]
    assert created.json()["version"] == 1 and created.json()["status"] == "draft"
    assert _client(student_account).get("/api/stage-reports/").json()["results"] == []
    assert _client(student_account).get(f"/api/stage-reports/{report_id}/").status_code == 404
    assert _client(admin).get(f"/api/stage-reports/{report_id}/").status_code == 200

    feedback_id = feedback.json()["id"]
    assert _client(student_account).patch(
        f"/api/student-feedbacks/{feedback_id}/", {"feeling": "hard"}, format="json",
    ).status_code == 200
    published = _client(trainer).post(f"/api/stage-reports/{report_id}/publish/", {}, format="json")
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["snapshot"]["feedback_distribution"]["hard"] == 1
    published_at = published.json()["published_at"]
    repeated = _client(trainer).post(f"/api/stage-reports/{report_id}/publish/", {}, format="json")
    assert repeated.status_code == 200 and repeated.json()["published_at"] == published_at
    assert _client(trainer).patch(
        f"/api/stage-reports/{report_id}/", {"trainer_comment": "不可覆盖"}, format="json",
    ).status_code == 409
    assert _client(trainer).post(f"/api/stage-reports/{report_id}/refresh/", {}, format="json").status_code == 409
    assert _client(trainer).delete(f"/api/stage-reports/{report_id}/").status_code == 405
    assert _client(student_account).patch(
        f"/api/student-feedbacks/{feedback_id}/", {"feeling": "easy"}, format="json",
    ).status_code == 200
    assert _client(trainer).patch(
        f"/api/class-records/{record.id}/", {"trainer_notes": "发布后修改的源评语"}, format="json",
    ).status_code == 200
    student_detail = _client(student_account).get(f"/api/stage-reports/{report_id}/")
    assert student_detail.status_code == 200
    assert student_detail.json()["snapshot"] == published.json()["snapshot"]

    second = _client(trainer).post("/api/stage-reports/", {
        **query, "trainer_comment": "修正版需新报告",
    }, format="json")
    assert second.status_code == 201 and second.json()["version"] == 2
    assert StageReport.objects.filter(student=student).count() == 2


def test_report_writer_relation_and_period_rules_are_rechecked():
    company, store, admin, trainer, _, student, _, _, _ = _result_fixture()
    other_trainer = UserAccount.objects.create_user(
        mobile="13852000003", password=PASSWORD, name="接任训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    today = timezone.localdate()
    invalid = _client(trainer).post("/api/stage-reports/", {
        "student_id": student.id,
        "start_date": today.isoformat(),
        "end_date": (today + timedelta(days=1)).isoformat(),
    }, format="json")
    assert invalid.status_code == 400
    draft = _client(trainer).post("/api/stage-reports/", {
        "student_id": student.id,
        "start_date": (today - timedelta(days=7)).isoformat(),
        "end_date": today.isoformat(),
    }, format="json")
    assert draft.status_code == 201
    report_id = draft.json()["id"]
    changed = _client(admin).patch(
        f"/api/students/{student.id}/", {"primary_trainer_id": other_trainer.id}, format="json",
    )
    assert changed.status_code == 200
    assert _client(trainer).get(f"/api/stage-reports/{report_id}/").status_code == 404
    assert _client(trainer).post(f"/api/stage-reports/{report_id}/publish/", {}, format="json").status_code == 404
    assert _client(other_trainer).get(f"/api/stage-reports/{report_id}/").status_code == 404
    assert _client(admin).get(f"/api/stage-reports/{report_id}/").status_code == 200
    new_report = _client(other_trainer).post("/api/stage-reports/", {
        "student_id": student.id,
        "start_date": (today - timedelta(days=7)).isoformat(),
        "end_date": today.isoformat(),
    }, format="json")
    assert new_report.status_code == 201 and new_report.json()["version"] == 2
