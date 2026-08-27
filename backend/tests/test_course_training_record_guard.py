from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone

import application.commands.scheduling as scheduling_commands
from application.commands.scheduling import cancel_course, update_course
from application.errors import ConflictError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fixed_roles():
    Role.objects.get_or_create(code=Role.Code.OWNER)


def parts(prefix=1):
    owner = UserAccount.objects.create_user(
        mobile=f"137400{prefix:05d}",
        password="Course-guard-password-42",
    )
    AccountRole.objects.create(account=owner, role=Role.objects.get(code=Role.Code.OWNER))
    coach = Coach.objects.create(name=f"教练-{prefix}")
    member = Member.objects.create(name=f"会员-{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"场馆-{prefix}", address="地址", status="active")
    now = timezone.now()
    course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=now + timedelta(hours=2),
        ends_at=now + timedelta(hours=3),
    )
    return owner, course, now


@pytest.mark.parametrize("operation", ["update", "cancel"])
def test_real_training_record_blocks_future_scheduled_course_change_and_rolls_back(operation):
    owner, course, now = parts(1 if operation == "update" else 2)
    record = TrainingRecord.objects.create(course=course, action_teaching="绕过命令写入")
    original_course = (
        course.coach_id,
        course.member_id,
        course.venue_id,
        course.starts_at,
        course.ends_at,
        course.schedule_status,
        course.cancelled_at,
        course.cancelled_by_id,
        course.cancellation_reason,
    )
    original_record = (record.course_id, record.action_teaching, record.updated_at)

    with pytest.raises(ConflictError) as caught:
        if operation == "update":
            update_course(
                actor_account_id=owner.id,
                course_id=course.id,
                starts_at=course.starts_at + timedelta(hours=2),
                ends_at=course.ends_at + timedelta(hours=2),
                clock=lambda: now,
            )
        else:
            cancel_course(
                actor_account_id=owner.id,
                course_id=course.id,
                cancellation_reason="不应保存",
                clock=lambda: now,
            )

    assert caught.value.code == "course_not_editable"
    course.refresh_from_db()
    record.refresh_from_db()
    assert (
        course.coach_id,
        course.member_id,
        course.venue_id,
        course.starts_at,
        course.ends_at,
        course.schedule_status,
        course.cancelled_at,
        course.cancelled_by_id,
        course.cancellation_reason,
    ) == original_course
    assert (record.course_id, record.action_teaching, record.updated_at) == original_record


def test_course_without_record_keeps_existing_update_and_cancel_behavior():
    update_owner, update_target, now = parts(3)
    new_starts = update_target.starts_at + timedelta(hours=2)
    new_ends = update_target.ends_at + timedelta(hours=2)

    updated = update_course(
        actor_account_id=update_owner.id,
        course_id=update_target.id,
        starts_at=new_starts,
        ends_at=new_ends,
        clock=lambda: now,
    )
    assert (updated.starts_at, updated.ends_at) == (new_starts, new_ends)
    assert not TrainingRecord.objects.filter(course=updated).exists()

    cancel_owner, cancel_target, cancel_now = parts(4)
    cancelled = cancel_course(
        actor_account_id=cancel_owner.id,
        course_id=cancel_target.id,
        cancellation_reason="正常取消",
        clock=lambda: cancel_now,
    )
    assert cancelled.schedule_status == Course.ScheduleStatus.CANCELLED
    assert cancelled.cancelled_by_id == cancel_owner.id
    assert cancelled.cancellation_reason == "正常取消"
    assert not TrainingRecord.objects.filter(course=cancelled).exists()


@pytest.mark.parametrize("operation", ["update", "cancel"])
def test_real_record_fact_is_checked_inside_transaction_after_course_lock(monkeypatch, operation):
    owner, course, now = parts(5 if operation == "update" else 6)
    events = []
    original_lock = scheduling_commands.locked_courses
    original_has_record = scheduling_commands.has_training_record

    def observed_lock(**kwargs):
        assert connection.in_atomic_block
        rows = original_lock(**kwargs)
        events.append(("course_locked", tuple(item.id for item in rows)))
        return rows

    def observed_record_fact(**kwargs):
        assert connection.in_atomic_block
        assert events == [("course_locked", (course.id,))]
        result = original_has_record(**kwargs)
        events.append(("record_checked", kwargs["course_id"], result))
        return result

    monkeypatch.setattr(scheduling_commands, "locked_courses", observed_lock)
    monkeypatch.setattr(scheduling_commands, "has_training_record", observed_record_fact)

    if operation == "update":
        update_course(
            actor_account_id=owner.id,
            course_id=course.id,
            clock=lambda: now,
        )
    else:
        cancel_course(
            actor_account_id=owner.id,
            course_id=course.id,
            clock=lambda: now,
        )

    assert events == [
        ("course_locked", (course.id,)),
        ("record_checked", course.id, False),
    ]
