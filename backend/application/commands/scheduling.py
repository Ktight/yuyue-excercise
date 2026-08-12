from collections.abc import Callable
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import Role, UserAccount
from apps.accounts.selectors import locked_accounts, role_codes_for_account
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.scheduling.rules import course_can_be_scheduled, course_times_are_valid
from apps.scheduling.selectors import (
    has_scheduled_overlap,
    locked_coaches,
    locked_courses,
    locked_members,
    locked_venues,
)
from apps.training.selectors import has_training_record
from apps.venues.models import Venue


Clock = Callable[[], datetime]


def _actor(actor_account_id: int) -> UserAccount:
    accounts = locked_accounts(account_ids=[actor_account_id])
    if not accounts:
        raise PermissionDenied()
    actor = accounts[0]
    if not actor.is_active or Role.Code.OWNER not in role_codes_for_account(account=actor):
        raise PermissionDenied()
    return actor


def _one(mapping, object_id: int, resource: str):
    try:
        return mapping[object_id]
    except KeyError:
        raise NotFoundError(details={"resource": resource, "id": object_id}) from None


def _now(clock: Clock) -> datetime:
    value = clock()
    if not timezone.is_aware(value):
        raise ValidationError(code="invalid_course_time", message="课程时间必须包含时区。")
    return value


def _require_schedulable(*, coach: Coach, member: Member, venue: Venue,
                         starts_at: datetime, ends_at: datetime, now: datetime) -> None:
    if not course_times_are_valid(starts_at=starts_at, ends_at=ends_at) or starts_at < now:
        raise ValidationError(code="invalid_course_time", message="课程时间无效。")
    if coach.status != Coach.Status.ACTIVE or member.status != Member.Status.ACTIVE or venue.status != Venue.Status.ACTIVE:
        raise ConflictError(code="course_resource_inactive", message="课程关联对象当前不可用。")
    if member.current_coach_id != coach.id:
        raise ConflictError(code="member_assignment_mismatch", message="会员当前教练与课程教练不一致。")
    if not course_can_be_scheduled(
        starts_at=starts_at, ends_at=ends_at, now=now, coach_id=coach.id,
        member_current_coach_id=member.current_coach_id, coach_status=coach.status,
        member_status=member.status, venue_status=venue.status,
    ):
        raise ConflictError(code="course_not_schedulable", message="课程当前不可安排。")


def _require_no_training_record(*, course_id: int) -> None:
    if has_training_record(course_id=course_id):
        raise _not_editable()


def _not_editable() -> ConflictError:
    return ConflictError(code="course_not_editable", message="课程当前不可修改或取消。")


@transaction.atomic
def create_course(*, actor_account_id: int, coach_id: int, member_id: int,
                  venue_id: int, starts_at: datetime, ends_at: datetime,
                  clock: Clock = timezone.now) -> Course:
    _actor(actor_account_id)
    coaches = {item.id: item for item in locked_coaches(coach_ids=[coach_id])}
    coach = _one(coaches, coach_id, "coach")
    members = {item.id: item for item in locked_members(member_ids=[member_id])}
    member = _one(members, member_id, "member")
    venues = {item.id: item for item in locked_venues(venue_ids=[venue_id])}
    venue = _one(venues, venue_id, "venue")
    now = _now(clock)
    _require_schedulable(coach=coach, member=member, venue=venue,
                         starts_at=starts_at, ends_at=ends_at, now=now)
    if has_scheduled_overlap(coach_id=coach.id, member_id=member.id, venue_id=venue.id,
                             starts_at=starts_at, ends_at=ends_at):
        raise ConflictError(code="course_time_conflict", message="所选时间段不可用。")
    return Course.objects.create(coach=coach, member=member, venue=venue,
                                 starts_at=starts_at, ends_at=ends_at,
                                 schedule_status=Course.ScheduleStatus.SCHEDULED)


@transaction.atomic
def update_course(*, actor_account_id: int, course_id: int,
                  coach_id: int | None = None, member_id: int | None = None,
                  venue_id: int | None = None, starts_at: datetime | None = None,
                  ends_at: datetime | None = None,
                  clock: Clock = timezone.now) -> Course:
    _actor(actor_account_id)
    courses = {item.id: item for item in locked_courses(course_ids=[course_id])}
    course = _one(courses, course_id, "course")

    target_coach_id = coach_id if coach_id is not None else course.coach_id
    target_member_id = member_id if member_id is not None else course.member_id
    target_venue_id = venue_id if venue_id is not None else course.venue_id
    coaches = {item.id: item for item in locked_coaches(coach_ids=[course.coach_id, target_coach_id])}
    members = {item.id: item for item in locked_members(member_ids=[course.member_id, target_member_id])}
    venues = {item.id: item for item in locked_venues(venue_ids=[course.venue_id, target_venue_id])}
    coach = _one(coaches, target_coach_id, "coach")
    member = _one(members, target_member_id, "member")
    venue = _one(venues, target_venue_id, "venue")
    now = _now(clock)

    if course.schedule_status != Course.ScheduleStatus.SCHEDULED or now >= course.starts_at:
        raise _not_editable()
    _require_no_training_record(course_id=course.id)
    target_starts = starts_at if starts_at is not None else course.starts_at
    target_ends = ends_at if ends_at is not None else course.ends_at
    _require_schedulable(coach=coach, member=member, venue=venue,
                         starts_at=target_starts, ends_at=target_ends, now=now)
    if has_scheduled_overlap(coach_id=coach.id, member_id=member.id, venue_id=venue.id,
                             starts_at=target_starts, ends_at=target_ends,
                             exclude_course_id=course.id):
        raise ConflictError(code="course_time_conflict", message="所选时间段不可用。")
    course.coach = coach
    course.member = member
    course.venue = venue
    course.starts_at = target_starts
    course.ends_at = target_ends
    course.save(update_fields=["coach", "member", "venue", "starts_at", "ends_at", "updated_at"])
    return course


@transaction.atomic
def cancel_course(*, actor_account_id: int, course_id: int,
                  cancellation_reason: str = "", clock: Clock = timezone.now) -> Course:
    actor = _actor(actor_account_id)
    courses = {item.id: item for item in locked_courses(course_ids=[course_id])}
    course = _one(courses, course_id, "course")
    now = _now(clock)
    if not isinstance(cancellation_reason, str):
        raise ValidationError(details={"field": "cancellation_reason", "code": "invalid"})
    if course.schedule_status != Course.ScheduleStatus.SCHEDULED or now >= course.starts_at:
        raise _not_editable()
    _require_no_training_record(course_id=course.id)
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = now
    course.cancelled_by = actor
    course.cancellation_reason = cancellation_reason
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by", "cancellation_reason", "updated_at"])
    return course
