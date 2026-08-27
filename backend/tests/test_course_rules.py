from datetime import datetime, timedelta, timezone

import pytest

from apps.scheduling.models import Course
from apps.scheduling.policies import can_view_course
from apps.scheduling.rules import (
    CourseDisplayStatus,
    course_can_be_scheduled,
    course_display_status,
    course_times_are_valid,
    time_ranges_overlap,
)


UTC = timezone.utc


@pytest.mark.parametrize(
    ("starts_at", "ends_at", "expected"),
    [
        (datetime(2026, 8, 10, 8, tzinfo=UTC), datetime(2026, 8, 10, 9, tzinfo=UTC), True),
        (datetime(2026, 8, 10, 8, tzinfo=UTC), datetime(2026, 8, 10, 8, tzinfo=UTC), False),
        (datetime(2026, 8, 10, 9, tzinfo=UTC), datetime(2026, 8, 10, 8, tzinfo=UTC), False),
        (datetime(2026, 8, 10, 8), datetime(2026, 8, 10, 9), False),
        (datetime(2026, 8, 10, 8, tzinfo=UTC), datetime(2026, 8, 10, 9), False),
        (datetime(2026, 8, 10, 8), datetime(2026, 8, 10, 9, tzinfo=UTC), False),
    ],
)
def test_course_times_require_aware_increasing_datetimes(starts_at, ends_at, expected) -> None:
    assert course_times_are_valid(starts_at=starts_at, ends_at=ends_at) is expected


@pytest.mark.parametrize(
    ("existing_start", "existing_end", "new_start", "new_end", "expected"),
    [
        (8, 9, 9, 10, False),
        (9, 10, 8, 9, False),
        (8, 10, 9, 11, True),
        (9, 11, 8, 10, True),
        (8, 11, 9, 10, True),
    ],
)
def test_time_ranges_use_half_open_intervals(
    existing_start, existing_end, new_start, new_end, expected
) -> None:
    day = datetime(2026, 8, 10, tzinfo=UTC)
    assert time_ranges_overlap(
        existing_starts_at=day + timedelta(hours=existing_start),
        existing_ends_at=day + timedelta(hours=existing_end),
        starts_at=day + timedelta(hours=new_start),
        ends_at=day + timedelta(hours=new_end),
    ) is expected


@pytest.mark.parametrize(
    "naive_fields",
    [
        {"existing_starts_at"},
        {"existing_ends_at"},
        {"starts_at"},
        {"ends_at"},
        {"existing_starts_at", "ends_at"},
        {"existing_starts_at", "existing_ends_at", "starts_at", "ends_at"},
    ],
)
def test_time_range_overlap_rejects_any_naive_datetime(naive_fields) -> None:
    values = {
        "existing_starts_at": datetime(2026, 8, 10, 8, tzinfo=UTC),
        "existing_ends_at": datetime(2026, 8, 10, 9, tzinfo=UTC),
        "starts_at": datetime(2026, 8, 10, 9, tzinfo=UTC),
        "ends_at": datetime(2026, 8, 10, 10, tzinfo=UTC),
    }
    for field in naive_fields:
        values[field] = values[field].replace(tzinfo=None)

    with pytest.raises(ValueError, match="aware datetimes"):
        time_ranges_overlap(**values)


@pytest.mark.parametrize(
    ("schedule_status", "now_offset", "expected"),
    [
        (Course.ScheduleStatus.SCHEDULED, -1, CourseDisplayStatus.SCHEDULED),
        (Course.ScheduleStatus.SCHEDULED, 0, CourseDisplayStatus.IN_PROGRESS),
        (Course.ScheduleStatus.SCHEDULED, 59, CourseDisplayStatus.IN_PROGRESS),
        (Course.ScheduleStatus.SCHEDULED, 60, CourseDisplayStatus.FINISHED),
        (Course.ScheduleStatus.CANCELLED, -1, CourseDisplayStatus.CANCELLED),
        (Course.ScheduleStatus.CANCELLED, 60, CourseDisplayStatus.CANCELLED),
    ],
)
def test_display_status_has_exact_time_boundaries(schedule_status, now_offset, expected) -> None:
    starts_at = datetime(2026, 8, 10, 15, 30, tzinfo=UTC)  # 23:30 Asia/Shanghai
    assert course_display_status(
        schedule_status=schedule_status,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(minutes=60),
        now=starts_at + timedelta(minutes=now_offset),
    ) is expected


@pytest.mark.parametrize(
    "naive_fields",
    [
        {"starts_at"},
        {"ends_at"},
        {"now"},
        {"starts_at", "now"},
        {"starts_at", "ends_at", "now"},
    ],
)
def test_display_status_rejects_any_naive_datetime(naive_fields) -> None:
    values = {
        "starts_at": datetime(2026, 8, 10, 8, tzinfo=UTC),
        "ends_at": datetime(2026, 8, 10, 9, tzinfo=UTC),
        "now": datetime(2026, 8, 10, 8, tzinfo=UTC),
    }
    for field in naive_fields:
        values[field] = values[field].replace(tzinfo=None)

    with pytest.raises(ValueError, match="aware datetimes"):
        course_display_status(
            schedule_status=Course.ScheduleStatus.SCHEDULED,
            **values,
        )


@pytest.mark.parametrize(
    "naive_fields",
    [
        {"starts_at"},
        {"ends_at"},
        {"now"},
        {"starts_at", "ends_at", "now"},
    ],
)
def test_scheduling_rejects_any_naive_datetime(naive_fields) -> None:
    values = {
        "starts_at": datetime(2026, 8, 10, 8, tzinfo=UTC),
        "ends_at": datetime(2026, 8, 10, 9, tzinfo=UTC),
        "now": datetime(2026, 8, 10, 8, tzinfo=UTC),
    }
    for field in naive_fields:
        values[field] = values[field].replace(tzinfo=None)

    assert not course_can_be_scheduled(
        **values,
        coach_id=7,
        member_current_coach_id=7,
        coach_status="active",
        member_status="active",
        venue_status="active",
    )


@pytest.mark.parametrize(
    ("start_delta", "coach_status", "member_status", "venue_status", "current_coach_id", "expected"),
    [
        (timedelta(0), "active", "active", "active", 7, True),
        (timedelta(microseconds=-1), "active", "active", "active", 7, False),
        (timedelta(hours=1), "disabled", "active", "active", 7, False),
        (timedelta(hours=1), "active", "disabled", "active", 7, False),
        (timedelta(hours=1), "active", "active", "disabled", 7, False),
        (timedelta(hours=1), "active", "active", "active", 8, False),
    ],
)
def test_scheduling_requires_future_time_active_resources_and_current_coach(
    start_delta, coach_status, member_status, venue_status, current_coach_id, expected
) -> None:
    now = datetime(2026, 8, 10, 8, tzinfo=UTC)
    starts_at = now + start_delta
    assert course_can_be_scheduled(
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=1),
        now=now,
        coach_id=7,
        member_current_coach_id=current_coach_id,
        coach_status=coach_status,
        member_status=member_status,
        venue_status=venue_status,
    ) is expected


@pytest.mark.parametrize(
    (
        "role_codes", "is_course_coach", "is_course_member", "coach_is_active",
        "member_is_active", "display_status", "expected",
    ),
    [
        ({"owner"}, False, False, False, False, CourseDisplayStatus.SCHEDULED, True),
        ({"coach"}, True, False, True, True, CourseDisplayStatus.SCHEDULED, True),
        ({"coach"}, False, False, True, True, CourseDisplayStatus.FINISHED, False),
        ({"member"}, False, True, True, True, CourseDisplayStatus.IN_PROGRESS, True),
        ({"member"}, False, False, True, True, CourseDisplayStatus.FINISHED, False),
        ({"coach"}, True, False, False, True, CourseDisplayStatus.SCHEDULED, False),
        ({"coach"}, True, False, False, True, CourseDisplayStatus.FINISHED, True),
        ({"coach"}, True, False, False, True, CourseDisplayStatus.CANCELLED, True),
        ({"member"}, False, True, True, False, CourseDisplayStatus.IN_PROGRESS, False),
        ({"member"}, False, True, True, False, CourseDisplayStatus.FINISHED, True),
        ({"owner", "coach"}, False, False, False, False, CourseDisplayStatus.SCHEDULED, True),
    ],
)
def test_course_view_policy_applies_relationship_status_and_role_union(
    role_codes, is_course_coach, is_course_member, coach_is_active,
    member_is_active, display_status, expected,
) -> None:
    assert can_view_course(
        role_codes=role_codes,
        is_course_coach=is_course_coach,
        is_course_member=is_course_member,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        display_status=display_status,
    ) is expected
