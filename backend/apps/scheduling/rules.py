from datetime import datetime
from enum import StrEnum

from django.utils import timezone


class CourseDisplayStatus(StrEnum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"
    CANCELLED = "cancelled"


def _require_aware_datetimes(*values: datetime) -> None:
    if not all(timezone.is_aware(value) for value in values):
        raise ValueError("course time rules require aware datetimes")


def course_times_are_valid(*, starts_at: datetime, ends_at: datetime) -> bool:
    return (
        timezone.is_aware(starts_at)
        and timezone.is_aware(ends_at)
        and starts_at < ends_at
    )


def time_ranges_overlap(
    *,
    existing_starts_at: datetime,
    existing_ends_at: datetime,
    starts_at: datetime,
    ends_at: datetime,
) -> bool:
    _require_aware_datetimes(
        existing_starts_at, existing_ends_at, starts_at, ends_at
    )
    return existing_starts_at < ends_at and existing_ends_at > starts_at


def course_display_status(
    *, schedule_status: str, starts_at: datetime, ends_at: datetime, now: datetime
) -> CourseDisplayStatus:
    _require_aware_datetimes(starts_at, ends_at, now)
    if schedule_status == "cancelled":
        return CourseDisplayStatus.CANCELLED
    if now < starts_at:
        return CourseDisplayStatus.SCHEDULED
    if now < ends_at:
        return CourseDisplayStatus.IN_PROGRESS
    return CourseDisplayStatus.FINISHED


def course_can_be_scheduled(
    *,
    starts_at: datetime,
    ends_at: datetime,
    now: datetime,
    coach_id: int,
    member_current_coach_id: int | None,
    coach_status: str,
    member_status: str,
    venue_status: str,
) -> bool:
    return (
        timezone.is_aware(now)
        and course_times_are_valid(starts_at=starts_at, ends_at=ends_at)
        and starts_at >= now
        and coach_status == "active"
        and member_status == "active"
        and venue_status == "active"
        and member_current_coach_id == coach_id
    )
