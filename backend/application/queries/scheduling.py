from dataclasses import dataclass
from datetime import datetime

from application.errors import NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import Role, UserAccount
from apps.accounts.selectors import role_codes_for_account
from apps.people.models import Coach, Member
from apps.people.selectors import coach_for_account, member_for_account
from apps.scheduling.models import Course
from apps.scheduling.rules import course_display_status, course_times_are_valid
from apps.scheduling.selectors import course_for_scope, courses_for_scope, courses_for_venue, venue_is_available
from apps.venues.models import Venue


@dataclass(frozen=True)
class CourseView:
    id: int
    coach_id: int
    coach_name: str
    member_id: int
    member_name: str
    member_ids: tuple[int, ...]
    member_names: tuple[str, ...]
    venue_id: int
    venue_name: str
    title: str
    description: str
    practice_reminder: str
    starts_at: datetime
    ends_at: datetime
    schedule_status: str
    display_status: str
    cancelled_at: datetime | None
    cancelled_by_id: int | None
    cancellation_reason: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class VenueAvailabilityView:
    venue_id: int
    starts_at: datetime
    ends_at: datetime
    is_available: bool


def _identity(account_id: int):
    try:
        account = UserAccount.objects.get(id=account_id)
    except UserAccount.DoesNotExist:
        raise PermissionDenied() from None
    if not account.is_active:
        raise PermissionDenied()
    roles = set(role_codes_for_account(account=account))
    coach = coach_for_account(account_id=account.id)
    member = member_for_account(account_id=account.id)
    return account, roles, coach, member


def _view(course: Course, now: datetime) -> CourseView:
    participants = tuple(course.participants.all())
    if not participants:
        participants = (course.member,)
    return CourseView(
        id=course.id, coach_id=course.coach_id, coach_name=course.coach.name,
        member_id=course.member_id, member_name=course.member.name,
        member_ids=tuple(member.id for member in participants),
        member_names=tuple(member.name for member in participants),
        venue_id=course.venue_id, venue_name=course.venue.name,
        title=course.title, description=course.description,
        practice_reminder=course.practice_reminder,
        starts_at=course.starts_at, ends_at=course.ends_at,
        schedule_status=course.schedule_status,
        display_status=course_display_status(schedule_status=course.schedule_status,
                                             starts_at=course.starts_at, ends_at=course.ends_at, now=now).value,
        cancelled_at=course.cancelled_at, cancelled_by_id=course.cancelled_by_id,
        cancellation_reason=course.cancellation_reason, created_at=course.created_at,
        updated_at=course.updated_at,
    )


def list_courses(*, actor_account_id: int, now: datetime) -> tuple[CourseView, ...]:
    _, roles, coach, member = _identity(actor_account_id)
    queryset = courses_for_scope(
        role_codes=roles, coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE), now=now,
    )
    return tuple(_view(course, now) for course in queryset)


def get_course(*, actor_account_id: int, course_id: int, now: datetime) -> CourseView:
    _, roles, coach, member = _identity(actor_account_id)
    course = course_for_scope(
        course_id=course_id, role_codes=roles,
        coach_id=coach.id if coach else None, member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE), now=now,
    )
    if course is None:
        raise NotFoundError(details={"resource": "course", "id": course_id})
    return _view(course, now)


def _owner(actor_account_id: int) -> None:
    _, roles, _, _ = _identity(actor_account_id)
    if Role.Code.OWNER not in roles:
        raise PermissionDenied()


def list_venue_courses(*, actor_account_id: int, venue_id: int, now: datetime) -> tuple[CourseView, ...]:
    _owner(actor_account_id)
    if not Venue.objects.filter(id=venue_id).exists():
        raise NotFoundError(details={"resource": "venue", "id": venue_id})
    return tuple(_view(course, now) for course in courses_for_venue(venue_id=venue_id))


def get_venue_availability(*, actor_account_id: int, venue_id: int,
                           starts_at: datetime, ends_at: datetime) -> VenueAvailabilityView:
    _owner(actor_account_id)
    if not Venue.objects.filter(id=venue_id).exists():
        raise NotFoundError(details={"resource": "venue", "id": venue_id})
    if not course_times_are_valid(starts_at=starts_at, ends_at=ends_at):
        raise ValidationError(code="invalid_course_time", message="课程时间无效。")
    return VenueAvailabilityView(venue_id=venue_id, starts_at=starts_at, ends_at=ends_at,
                                 is_available=venue_is_available(venue_id=venue_id,
                                                                 starts_at=starts_at, ends_at=ends_at))
