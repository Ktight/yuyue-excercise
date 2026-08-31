from datetime import timedelta

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import PROTECT, ProtectedError
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course, CourseMedia, CourseParticipant
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def _course_parts():
    coach = Coach.objects.create(name="林教练")
    member = Member.objects.create(name="甲会员")
    venue = Venue.objects.create(name="一号馆", address="一号路", status="active")
    starts_at = timezone.now() + timedelta(days=1)
    return coach, member, venue, starts_at, starts_at + timedelta(hours=1)


def _assert_check_error(error: IntegrityError, constraint_name: str) -> None:
    database_error = error.__cause__
    assert database_error is not None
    if connection.vendor == "postgresql":
        assert getattr(database_error, "sqlstate", None) == "23514"
        diagnostics = getattr(database_error, "diag", None)
        assert diagnostics is not None
        assert diagnostics.table_name == Course._meta.db_table
        assert diagnostics.constraint_name == constraint_name
        return
    if connection.vendor == "sqlite":
        assert str(database_error) == f"CHECK constraint failed: {constraint_name}"
        return
    pytest.fail(f"unsupported database vendor: {connection.vendor}")


def _assert_invalid_course(constraint_name: str, **overrides) -> None:
    coach, member, venue, starts_at, ends_at = _course_parts()
    values = {
        "coach": coach,
        "member": member,
        "venue": venue,
        "starts_at": starts_at,
        "ends_at": ends_at,
    }
    values.update(overrides)
    with pytest.raises(IntegrityError) as exc_info:
        with transaction.atomic():
            Course.objects.create(**values)
    _assert_check_error(exc_info.value, constraint_name)


def test_legacy_course_models_remain_registered_and_persist_aware_times() -> None:
    coach, member, venue, starts_at, ends_at = _course_parts()
    course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=starts_at,
        ends_at=ends_at,
    )

    course.refresh_from_db()
    registered_models = set(apps.get_app_config("scheduling").get_models())
    assert {Course, CourseParticipant, CourseMedia}.issubset(registered_models)
    assert {field.name for field in Course._meta.concrete_fields} == {
        "id", "coach", "member", "venue", "starts_at", "ends_at",
        "schedule_status", "cancelled_at", "cancelled_by",
        "cancellation_reason", "title", "description", "practice_reminder",
        "created_at", "updated_at",
    }
    assert course.schedule_status == Course.ScheduleStatus.SCHEDULED
    assert course.cancelled_at is None
    assert course.cancelled_by_id is None
    assert course.cancellation_reason == ""
    assert timezone.is_aware(course.starts_at)
    assert timezone.is_aware(course.ends_at)
    assert course.created_at is not None
    assert course.updated_at is not None


def test_course_declares_expected_constraints_and_indexes() -> None:
    assert {constraint.name for constraint in Course._meta.constraints} == {
        "scheduling_course_time_order",
        "scheduling_course_status_valid",
        "scheduling_course_cancel_fields",
    }
    expected_indexes = {
        "sched_course_coach_time_idx": ("coach", "schedule_status", "starts_at"),
        "sched_course_member_time_idx": ("member", "schedule_status", "starts_at"),
        "sched_course_venue_time_idx": ("venue", "schedule_status", "starts_at"),
        "sched_course_member_hist_idx": ("member", "-starts_at"),
    }
    assert {index.name: tuple(index.fields) for index in Course._meta.indexes} == expected_indexes
    with connection.cursor() as cursor:
        database_constraints = connection.introspection.get_constraints(
            cursor, Course._meta.db_table
        )
    for name in expected_indexes:
        assert database_constraints[name]["index"] is True
    for name in {constraint.name for constraint in Course._meta.constraints}:
        assert database_constraints[name]["check"] is True


@pytest.mark.parametrize("invalid_duration", [timedelta(0), timedelta(hours=-1)])
def test_database_rejects_non_increasing_course_times(invalid_duration) -> None:
    starts_at = timezone.now() + timedelta(days=1)
    _assert_invalid_course(
        "scheduling_course_time_order",
        starts_at=starts_at,
        ends_at=starts_at + invalid_duration,
    )


def test_database_rejects_unknown_schedule_status() -> None:
    _assert_invalid_course("scheduling_course_status_valid", schedule_status="unknown")


@pytest.mark.parametrize(
    "overrides",
    [
        {"cancelled_at": timezone.now()},
        {"cancellation_reason": "临时有事"},
        {"schedule_status": "cancelled"},
        {"schedule_status": "cancelled", "cancelled_at": timezone.now()},
    ],
)
def test_database_rejects_invalid_cancellation_field_combinations(overrides) -> None:
    _assert_invalid_course("scheduling_course_cancel_fields", **overrides)


def test_cancelled_course_preserves_all_relationships() -> None:
    coach, member, venue, starts_at, ends_at = _course_parts()
    actor = UserAccount.objects.create_user(mobile="13800003000")
    course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=starts_at,
        ends_at=ends_at,
        schedule_status=Course.ScheduleStatus.CANCELLED,
        cancelled_at=timezone.now(),
        cancelled_by=actor,
        cancellation_reason="临时有事",
    )

    course.refresh_from_db()
    assert (course.coach, course.member, course.venue, course.cancelled_by) == (
        coach, member, venue, actor
    )
    assert member.current_coach_id is None
    for field_name in ("coach", "member", "venue", "cancelled_by"):
        assert Course._meta.get_field(field_name).remote_field.on_delete is PROTECT

    for related in (coach, member, venue, actor):
        with pytest.raises(ProtectedError) as exc_info:
            related.delete()
        assert set(exc_info.value.protected_objects) == {course}
    assert Course.objects.filter(pk=course.pk).exists()
