"""PostgreSQL-only proof for training-plan locking and sequence allocation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from application.commands.v2_class_records import create_class_record
from application.commands.v2_scheduling import create_booking, record_attendance
from application.commands.v2_training_plans import create_training_plan
from application.errors import ConflictError
from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord, TrainingPlan
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="需要 PostgreSQL 行锁语义"),
]

PASSWORD = "Strong-test-password-42"
POSES = {"warmup": [], "main": [], "cooldown": []}


def _run_concurrently(functions):
    barrier = Barrier(len(functions))

    def execute(function):
        close_old_connections()
        barrier.wait(timeout=10)
        try:
            return ("ok", function())
        except ConflictError as exc:
            return (exc.code, None)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=len(functions)) as pool:
        return list(pool.map(execute, functions))


def _owned_fixture():
    company, store, admin, trainer, student_account, student, entitlement, schedule = v2_fixture(
        capacity=2, balance=4,
    )
    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer", "updated_at"])
    return company, store, admin, trainer, student_account, student, entitlement, schedule


def _plan_values(student):
    today = timezone.localdate()
    return {
        "student_id": student.id,
        "title": "并发规划",
        "start_date": today - timedelta(days=7),
        "end_date": today + timedelta(days=76),
        "target_frequency_per_week": 2,
        "goal_description": "验证数据库并发边界",
        "focus_tags": ["并发"],
    }


def test_concurrent_creation_leaves_exactly_one_active_plan():
    _, _, _, trainer, _, student, _, _ = _owned_fixture()
    values = _plan_values(student)

    results = _run_concurrently([
        lambda: create_training_plan(actor_account_id=trainer.id, **values),
        lambda: create_training_plan(actor_account_id=trainer.id, **values),
    ])

    assert sorted(code for code, _ in results) == ["active_training_plan_exists", "ok"]
    assert TrainingPlan.objects.filter(
        model_version=TrainingPlan.ModelVersion.V2,
        student=student,
        status=TrainingPlan.Status.ACTIVE,
    ).count() == 1


def _attendance(schedule, trainer, student_account, student):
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


def test_concurrent_class_records_allocate_distinct_monotonic_plan_sessions():
    _, _, _, trainer, student_account, student, _, first_schedule = _owned_fixture()
    plan = create_training_plan(actor_account_id=trainer.id, **_plan_values(student))
    second_schedule = CourseSchedule.objects.create(
        company=first_schedule.company, store=first_schedule.store, room=first_schedule.room,
        course_template=first_schedule.course_template,
        course_name_snapshot=first_schedule.course_name_snapshot,
        category_snapshot=first_schedule.category_snapshot,
        trainer=trainer,
        starts_at=first_schedule.ends_at + timedelta(hours=1),
        ends_at=first_schedule.ends_at + timedelta(hours=2),
        capacity=first_schedule.capacity,
        count_cost_snapshot=first_schedule.count_cost_snapshot,
        stored_value_cost_snapshot=first_schedule.stored_value_cost_snapshot,
        status=CourseSchedule.Status.PUBLISHED,
    )
    first_attendance = _attendance(first_schedule, trainer, student_account, student)
    second_attendance = _attendance(second_schedule, trainer, student_account, student)

    results = _run_concurrently([
        lambda: create_class_record(
            actor_account_id=trainer.id,
            attendance_id=first_attendance.id,
            data={"theme": "并发第一课", "pose_sequence": POSES},
        ),
        lambda: create_class_record(
            actor_account_id=trainer.id,
            attendance_id=second_attendance.id,
            data={"theme": "并发第二课", "pose_sequence": POSES},
        ),
    ])

    assert [code for code, _ in results] == ["ok", "ok"]
    assert set(ClassRecord.objects.filter(plan=plan).values_list("session_number", flat=True)) == {1, 2}
    plan.refresh_from_db()
    assert plan.next_session_number == 3
