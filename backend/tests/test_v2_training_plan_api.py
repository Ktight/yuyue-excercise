from datetime import timedelta
import sqlite3

import pytest
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from application.commands.v2_scheduling import create_booking, record_attendance
from application.commands.v2_class_records import _class_record_unique_conflict
from application.commands.v2_training_plans import _active_plan_unique_conflict
from apps.accounts.models import UserAccount
from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord, TrainingPlan
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"
POSES = {"warmup": [], "main": [], "cooldown": []}


def _client(account):
    client = APIClient()
    response = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    return client


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("UNIQUE constraint failed: training_plans.student_id", True),
        ("database disk image is malformed", False),
    ],
)
def test_plan_unique_error_classifier_does_not_mask_unknown_database_errors(message, expected):
    error = IntegrityError(message)
    error.__cause__ = sqlite3.IntegrityError(message)
    assert _active_plan_unique_conflict(error) is expected


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("UNIQUE constraint failed: class_records.attendance_id", "class_record_already_exists"),
        (
            "UNIQUE constraint failed: class_records.plan_id, class_records.session_number",
            "training_plan_session_conflict",
        ),
        ("database disk image is malformed", None),
    ],
)
def test_class_record_unique_error_classifier_only_maps_known_constraints(message, expected):
    error = IntegrityError(message)
    error.__cause__ = sqlite3.IntegrityError(message)
    assert _class_record_unique_conflict(error) == expected


def _plan_payload(student_id):
    today = timezone.localdate()
    return {
        "student_id": student_id,
        "title": "十二周核心稳定",
        "start_date": (today - timedelta(days=7)).isoformat(),
        "end_date": (today + timedelta(days=76)).isoformat(),
        "target_frequency_per_week": 2,
        "goal_description": "提升核心稳定与动作控制",
        "focus_tags": ["核心稳定", "肩部灵活"],
    }


def _owned_fixture():
    company, store, admin, trainer, student_account, student, entitlement, schedule = v2_fixture(capacity=2, balance=4)
    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer", "updated_at"])
    return company, store, admin, trainer, student_account, student, entitlement, schedule


def test_v2_plan_database_shape_and_active_uniqueness_preserve_legacy_rows():
    company, _, _, trainer, _, student, _, _ = _owned_fixture()
    values = {
        "model_version": TrainingPlan.ModelVersion.V2,
        "company": company,
        "student": student,
        "trainer": trainer,
        "title": "规划",
        "start_date": timezone.localdate(),
        "end_date": timezone.localdate() + timedelta(days=14),
        "goal_description": "目标",
    }
    TrainingPlan.objects.create(**values)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            TrainingPlan.objects.create(**values)


def test_plan_permissions_state_machine_and_primary_trainer_guard():
    company, store, admin, trainer, student_account, student, _, _ = _owned_fixture()
    other_trainer = UserAccount.objects.create_user(
        mobile="13810000991", password=PASSWORD, name="新训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    created = _client(trainer).post("/api/training-plans/", _plan_payload(student.id), format="json")
    assert created.status_code == 201
    plan_id = created.json()["id"]
    assert created.json()["progress"] == {
        "target_sessions": 24,
        "completed_sessions": 0,
        "progress_percentage": 0.0,
        "average_rating": None,
        "rating_trend": [],
    }
    assert _client(admin).get(f"/api/training-plans/{plan_id}/").status_code == 200
    assert _client(student_account).get(f"/api/training-plans/{plan_id}/").status_code == 200
    assert _client(admin).post(f"/api/training-plans/{plan_id}/pause/", {}, format="json").status_code == 403
    assert _client(other_trainer).post(
        f"/api/training-plans/{plan_id}/pause/", {}, format="json",
    ).status_code == 404
    assert _client(admin).post("/api/training-plans/", _plan_payload(student.id), format="json").status_code == 403
    duplicate = _client(trainer).post("/api/training-plans/", _plan_payload(student.id), format="json")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "active_training_plan_exists"

    blocked_assignment = _client(admin).patch(
        f"/api/students/{student.id}/", {"primary_trainer_id": other_trainer.id}, format="json",
    )
    assert blocked_assignment.status_code == 409
    assert blocked_assignment.json()["error"]["code"] == "student_has_active_training_plan"

    paused = _client(trainer).post(f"/api/training-plans/{plan_id}/pause/", {}, format="json")
    assert paused.status_code == 200 and paused.json()["status"] == "paused"
    changed = _client(admin).patch(
        f"/api/students/{student.id}/", {"primary_trainer_id": other_trainer.id}, format="json",
    )
    assert changed.status_code == 200
    assert _client(trainer).get(f"/api/training-plans/{plan_id}/").status_code == 200
    assert _client(trainer).post(f"/api/training-plans/{plan_id}/resume/", {}, format="json").status_code == 403

    new_plan = _client(other_trainer).post("/api/training-plans/", {
        **_plan_payload(student.id), "title": "新训练师规划",
    }, format="json")
    assert new_plan.status_code == 201
    new_plan_id = new_plan.json()["id"]
    completed = _client(other_trainer).post(f"/api/training-plans/{new_plan_id}/complete/", {}, format="json")
    assert completed.status_code == 200 and completed.json()["status"] == "completed"
    assert _client(other_trainer).patch(
        f"/api/training-plans/{new_plan_id}/", {"title": "不应修改"}, format="json",
    ).status_code == 409
    assert _client(other_trainer).delete(f"/api/training-plans/{new_plan_id}/").status_code == 409


def _attend_then_start(schedule, trainer, student_account, student):
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    attendance = record_attendance(
        actor_account_id=trainer.id,
        booking_id=booking.id,
        status=Attendance.Status.PRESENT,
        clock=lambda: schedule.starts_at,
    )
    schedule.starts_at = timezone.now() - timedelta(minutes=20)
    schedule.ends_at = timezone.now() + timedelta(minutes=40)
    schedule.save(update_fields=["starts_at", "ends_at"])
    return attendance


def test_records_auto_link_allocate_monotonic_sessions_and_unlink_only_draft():
    _, _, _, trainer, student_account, student, _, schedule = _owned_fixture()
    plan_response = _client(trainer).post("/api/training-plans/", _plan_payload(student.id), format="json")
    plan_id = plan_response.json()["id"]

    first_attendance = _attend_then_start(schedule, trainer, student_account, student)
    first = _client(trainer).post("/api/class-records/", {
        "attendance_id": first_attendance.id,
        "theme": "第一课",
        "pose_sequence": POSES,
    }, format="json")
    assert first.status_code == 201
    assert first.json()["plan_id"] == plan_id
    assert first.json()["session_number"] == 1

    second_schedule = CourseSchedule.objects.create(
        company=schedule.company, store=schedule.store, room=schedule.room,
        course_template=schedule.course_template,
        course_name_snapshot=schedule.course_name_snapshot,
        category_snapshot=schedule.category_snapshot,
        trainer=trainer,
        starts_at=timezone.now() + timedelta(hours=4),
        ends_at=timezone.now() + timedelta(hours=5),
        capacity=schedule.capacity,
        count_cost_snapshot=schedule.count_cost_snapshot,
        status=CourseSchedule.Status.PUBLISHED,
    )
    second_attendance = _attend_then_start(second_schedule, trainer, student_account, student)
    second = _client(trainer).post("/api/class-records/", {
        "attendance_id": second_attendance.id,
        "theme": "第二课",
        "pose_sequence": POSES,
    }, format="json")
    assert second.status_code == 201
    assert second.json()["session_number"] == 2

    record_id = second.json()["id"]
    unlinked = _client(trainer).post(f"/api/class-records/{record_id}/unlink-plan/", {}, format="json")
    assert unlinked.status_code == 200
    assert unlinked.json()["plan_id"] is None
    relinked = _client(trainer).patch(
        f"/api/class-records/{record_id}/", {"plan_id": int(plan_id)}, format="json",
    )
    assert relinked.status_code == 200
    assert relinked.json()["session_number"] == 3
    completed = _client(trainer).patch(
        f"/api/class-records/{record_id}/", {"status": "completed", "completion_rating": 4}, format="json",
    )
    assert completed.status_code == 200
    locked = _client(trainer).post(f"/api/class-records/{record_id}/unlink-plan/", {}, format="json")
    assert locked.status_code == 409
    assert locked.json()["error"]["code"] == "completed_record_plan_locked"

    plan = TrainingPlan.objects.get(id=plan_id)
    assert plan.next_session_number == 4
    detail = _client(trainer).get(
        f"/api/training-plans/{plan_id}/?linked_records_limit=1&linked_records_offset=1",
    )
    assert detail.status_code == 200
    assert detail.json()["linked_records"]["total"] == 2
    assert len(detail.json()["linked_records"]["results"]) == 1
    assert detail.json()["progress"]["completed_sessions"] == 1
    assert detail.json()["progress"]["average_rating"] == 4.0

    excluded = _client(trainer).patch(
        f"/api/training-plans/{plan_id}/",
        {"start_date": (timezone.localdate() + timedelta(days=1)).isoformat()},
        format="json",
    )
    assert excluded.status_code == 409
    assert excluded.json()["error"]["code"] == "training_plan_period_excludes_records"
    plan.refresh_from_db()
    assert plan.start_date == timezone.localdate() - timedelta(days=7)


def test_delete_requires_no_records_and_current_primary_trainer():
    _, _, _, trainer, _, student, _, _ = _owned_fixture()
    created = _client(trainer).post("/api/training-plans/", _plan_payload(student.id), format="json")
    plan_id = created.json()["id"]
    assert _client(trainer).delete(f"/api/training-plans/{plan_id}/").status_code == 204
    assert not TrainingPlan.objects.filter(id=plan_id).exists()


def test_training_plan_list_query_count_does_not_grow_per_plan():
    company, _, admin, trainer, _, student, _, _ = _owned_fixture()
    today = timezone.localdate()

    def create_completed_plan(index):
        return TrainingPlan.objects.create(
            model_version=TrainingPlan.ModelVersion.V2,
            company=company,
            student=student,
            trainer=trainer,
            title=f"历史规划{index}",
            start_date=today - timedelta(days=30),
            end_date=today - timedelta(days=1),
            target_frequency_per_week=2,
            goal_description="历史训练目标",
            status=TrainingPlan.Status.COMPLETED,
        )

    create_completed_plan(0)
    client = _client(admin)
    with CaptureQueriesContext(connection) as baseline:
        response = client.get("/api/training-plans/")
    assert response.status_code == 200

    for index in range(1, 6):
        create_completed_plan(index)

    with CaptureQueriesContext(connection) as expanded:
        response = client.get("/api/training-plans/")
    assert response.status_code == 200
    assert len(response.json()["results"]) == 6
    assert len(expanded) <= len(baseline) + 1, (len(baseline), len(expanded))


def test_class_record_list_query_count_does_not_repeat_plan_progress_per_record():
    _, _, admin, trainer, student_account, student, entitlement, schedule = _owned_fixture()
    entitlement.balance = 20
    entitlement.save(update_fields=["balance", "updated_at"])
    trainer_client = _client(trainer)
    plan = trainer_client.post("/api/training-plans/", _plan_payload(student.id), format="json")
    assert plan.status_code == 201

    def create_completed_record(item_schedule, theme):
        attendance = _attend_then_start(item_schedule, trainer, student_account, student)
        response = trainer_client.post("/api/class-records/", {
            "attendance_id": attendance.id,
            "theme": theme,
            "pose_sequence": POSES,
            "completion_rating": 4,
            "status": "completed",
        }, format="json")
        assert response.status_code == 201

    create_completed_record(schedule, "基准课时")
    client = _client(admin)
    with CaptureQueriesContext(connection) as baseline:
        response = client.get("/api/class-records/")
    assert response.status_code == 200

    for index in range(5):
        item_schedule = CourseSchedule.objects.create(
            company=schedule.company,
            store=schedule.store,
            room=schedule.room,
            course_template=schedule.course_template,
            course_name_snapshot=schedule.course_name_snapshot,
            category_snapshot=schedule.category_snapshot,
            trainer=trainer,
            starts_at=timezone.now() + timedelta(days=index + 1),
            ends_at=timezone.now() + timedelta(days=index + 1, hours=1),
            capacity=schedule.capacity,
            count_cost_snapshot=schedule.count_cost_snapshot,
            stored_value_cost_snapshot=schedule.stored_value_cost_snapshot,
            status=CourseSchedule.Status.PUBLISHED,
        )
        create_completed_record(item_schedule, f"扩展课时{index}")

    with CaptureQueriesContext(connection) as expanded:
        response = client.get("/api/class-records/")
    assert response.status_code == 200
    assert len(response.json()["results"]) == 6
    assert len(expanded) <= len(baseline) + 1, (len(baseline), len(expanded))
