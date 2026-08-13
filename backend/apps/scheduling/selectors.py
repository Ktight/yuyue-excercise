from collections.abc import Collection
from datetime import datetime

from django.db.models import Q, QuerySet

from apps.people.models import Coach, Member
from apps.venues.models import Venue

from .models import Course


def locked_courses(*, course_ids: Collection[int]) -> tuple[Course, ...]:
    ids = sorted(set(course_ids))
    return tuple(
        Course.objects.select_for_update().filter(id__in=ids).order_by("id")
    )


def locked_coaches(*, coach_ids: Collection[int]) -> tuple[Coach, ...]:
    ids = sorted(set(coach_ids))
    return tuple(
        Coach.objects.select_for_update().filter(id__in=ids).order_by("id")
    )


def locked_members(*, member_ids: Collection[int]) -> tuple[Member, ...]:
    ids = sorted(set(member_ids))
    return tuple(
        Member.objects.select_for_update().filter(id__in=ids).order_by("id")
    )


def locked_venues(*, venue_ids: Collection[int]) -> tuple[Venue, ...]:
    ids = sorted(set(venue_ids))
    return tuple(
        Venue.objects.select_for_update().filter(id__in=ids).order_by("id")
    )


def _resource_filter(
    *, coach_id: int | None, member_id: int | None, venue_id: int | None
) -> Q:
    query = Q()
    supplied = False
    if coach_id is not None:
        query |= Q(coach_id=coach_id)
        supplied = True
    if member_id is not None:
        query |= Q(member_id=member_id)
        supplied = True
    if venue_id is not None:
        query |= Q(venue_id=venue_id)
        supplied = True
    if not supplied:
        raise ValueError("at least one course resource ID is required")
    return query


def has_scheduled_overlap(
    *,
    starts_at: datetime,
    ends_at: datetime,
    coach_id: int | None = None,
    member_id: int | None = None,
    venue_id: int | None = None,
    exclude_course_id: int | None = None,
) -> bool:
    courses = Course.objects.filter(
        _resource_filter(
            coach_id=coach_id, member_id=member_id, venue_id=venue_id
        ),
        schedule_status=Course.ScheduleStatus.SCHEDULED,
        starts_at__lt=ends_at,
        ends_at__gt=starts_at,
    )
    if exclude_course_id is not None:
        courses = courses.exclude(id=exclude_course_id)
    return courses.exists()


def has_unfinished_course(
    *,
    now: datetime,
    coach_id: int | None = None,
    member_id: int | None = None,
    venue_id: int | None = None,
) -> bool:
    return Course.objects.filter(
        _resource_filter(
            coach_id=coach_id, member_id=member_id, venue_id=venue_id
        ),
        schedule_status=Course.ScheduleStatus.SCHEDULED,
        ends_at__gt=now,
    ).exists()


def venue_is_available(
    *, venue_id: int, starts_at: datetime, ends_at: datetime
) -> bool:
    return not has_scheduled_overlap(
        venue_id=venue_id, starts_at=starts_at, ends_at=ends_at
    )


def courses_for_scope(
    *,
    role_codes: Collection[str],
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> QuerySet[Course]:
    courses = Course.objects.select_related("coach", "member", "venue")
    if "owner" in role_codes:
        return courses.order_by("-starts_at", "-id")

    scope = Q(pk__in=[])
    historical = Q(schedule_status=Course.ScheduleStatus.CANCELLED) | Q(
        ends_at__lte=now
    )
    if "coach" in role_codes and coach_id is not None:
        coach_scope = Q(coach_id=coach_id)
        if not coach_is_active:
            coach_scope &= historical
        scope |= coach_scope
    if "member" in role_codes and member_id is not None:
        member_scope = Q(member_id=member_id)
        if not member_is_active:
            member_scope &= historical
        scope |= member_scope
    return courses.filter(scope).order_by("-starts_at", "-id")


def course_for_scope(
    *,
    course_id: int,
    role_codes: Collection[str],
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> Course | None:
    return courses_for_scope(
        role_codes=role_codes,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    ).filter(id=course_id).first()


def courses_for_venue(*, venue_id: int) -> QuerySet[Course]:
    return Course.objects.select_related("coach", "member", "venue").filter(
        venue_id=venue_id,
    ).order_by("-starts_at", "-id")
