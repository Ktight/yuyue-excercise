from collections.abc import Callable
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import Role, UserAccount
from apps.accounts.selectors import locked_accounts, role_codes_for_account
from apps.people.models import Coach, Member
from apps.people.selectors import member_for_account
from apps.scheduling.models import Course, CourseParticipant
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


def _active_actor(actor_account_id: int) -> tuple[UserAccount, tuple[str, ...]]:
    accounts = locked_accounts(account_ids=[actor_account_id])
    if not accounts:
        raise PermissionDenied()
    actor = accounts[0]
    if not actor.is_active:
        raise PermissionDenied()
    return actor, role_codes_for_account(account=actor)


def _actor(actor_account_id: int) -> UserAccount:
    actor, role_codes = _active_actor(actor_account_id)
    if Role.Code.OWNER not in role_codes:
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


def _course_copy(*, title: str, description: str, practice_reminder: str) -> tuple[str, str, str]:
    if not all(isinstance(value, str) for value in (title, description, practice_reminder)):
        raise ValidationError(code="invalid_course_content", message="课程文案必须是字符串。")
    title = title.strip()
    description = description.strip()
    practice_reminder = practice_reminder.strip()
    if not title or len(title) > 120:
        raise ValidationError(code="invalid_course_content", message="课程名称不能为空且不能超过120个字符。")
    if len(description) > 4000 or len(practice_reminder) > 4000:
        raise ValidationError(code="invalid_course_content", message="课程介绍或练习提醒过长。")
    return title, description, practice_reminder


def _member_ids(*, primary_member_id: int, participant_ids: list[int] | tuple[int, ...] | None) -> tuple[int, ...]:
    raw_ids = [primary_member_id] if participant_ids is None else list(participant_ids)
    if not raw_ids or any(isinstance(value, bool) or not isinstance(value, int) or value <= 0 for value in raw_ids):
        raise ValidationError(code="invalid_course_members", message="课程至少需要一名有效会员。")
    ordered = tuple(dict.fromkeys(raw_ids))
    if primary_member_id not in ordered:
        ordered = (primary_member_id, *ordered)
    if len(ordered) > 50:
        raise ValidationError(code="invalid_course_members", message="单节课程最多选择50名会员。")
    return ordered


def _require_members(*, members: tuple[Member, ...], coach: Coach) -> None:
    if any(member.status != Member.Status.ACTIVE for member in members):
        raise ConflictError(code="course_resource_inactive", message="课程关联对象当前不可用。")
    if any(member.current_coach_id != coach.id for member in members):
        raise ConflictError(code="member_assignment_mismatch", message="课程会员必须归属于所选教练。")


def _replace_participants(*, course: Course, member_ids: tuple[int, ...]) -> None:
    CourseParticipant.objects.filter(course_id=course.id).exclude(member_id__in=member_ids).delete()
    existing = set(CourseParticipant.objects.filter(course_id=course.id).values_list("member_id", flat=True))
    CourseParticipant.objects.bulk_create(
        CourseParticipant(course_id=course.id, member_id=member_id)
        for member_id in member_ids if member_id not in existing
    )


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
                  member_ids: list[int] | tuple[int, ...] | None = None,
                  title: str = "私教课程", description: str = "",
                  practice_reminder: str = "",
                  clock: Clock = timezone.now) -> Course:
    _actor(actor_account_id)
    coaches = {item.id: item for item in locked_coaches(coach_ids=[coach_id])}
    coach = _one(coaches, coach_id, "coach")
    participant_ids = _member_ids(primary_member_id=member_id, participant_ids=member_ids)
    members = {item.id: item for item in locked_members(member_ids=participant_ids)}
    if len(members) != len(participant_ids):
        missing_id = next(value for value in participant_ids if value not in members)
        raise NotFoundError(details={"resource": "member", "id": missing_id})
    participants = tuple(members[value] for value in participant_ids)
    member = participants[0]
    venues = {item.id: item for item in locked_venues(venue_ids=[venue_id])}
    venue = _one(venues, venue_id, "venue")
    now = _now(clock)
    title, description, practice_reminder = _course_copy(
        title=title, description=description, practice_reminder=practice_reminder,
    )
    _require_schedulable(coach=coach, member=member, venue=venue,
                         starts_at=starts_at, ends_at=ends_at, now=now)
    _require_members(members=participants, coach=coach)
    if has_scheduled_overlap(coach_id=coach.id, member_ids=participant_ids, venue_id=venue.id,
                             starts_at=starts_at, ends_at=ends_at):
        raise ConflictError(code="course_time_conflict", message="所选时间段不可用。")
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   title=title, description=description,
                                   practice_reminder=practice_reminder,
                                   starts_at=starts_at, ends_at=ends_at,
                                   schedule_status=Course.ScheduleStatus.SCHEDULED)
    _replace_participants(course=course, member_ids=participant_ids)
    return course


@transaction.atomic
def update_course(*, actor_account_id: int, course_id: int,
                  coach_id: int | None = None, member_id: int | None = None,
                  member_ids: list[int] | tuple[int, ...] | None = None,
                  venue_id: int | None = None, starts_at: datetime | None = None,
                  ends_at: datetime | None = None,
                  title: str | None = None, description: str | None = None,
                  practice_reminder: str | None = None,
                  clock: Clock = timezone.now) -> Course:
    _actor(actor_account_id)
    courses = {item.id: item for item in locked_courses(course_ids=[course_id])}
    course = _one(courses, course_id, "course")

    target_title, target_description, target_reminder = _course_copy(
        title=title if title is not None else course.title,
        description=description if description is not None else course.description,
        practice_reminder=practice_reminder if practice_reminder is not None else course.practice_reminder,
    )
    content_changed = any(
        value is not None for value in (title, description, practice_reminder)
    )
    schedule_changed = any(
        value is not None
        for value in (coach_id, member_id, member_ids, venue_id, starts_at, ends_at)
    )
    if content_changed and not schedule_changed:
        # Course presentation copy is maintained by the back office and may be
        # corrected after delivery. This branch is deliberately narrower than
        # an empty/no-op update, which must still take the full locked schedule
        # validation path below.
        course.title = target_title
        course.description = target_description
        course.practice_reminder = target_reminder
        course.save(
            update_fields=[
                "title",
                "description",
                "practice_reminder",
                "updated_at",
            ]
        )
        return course

    target_coach_id = coach_id if coach_id is not None else course.coach_id
    current_participant_ids = tuple(course.participants.order_by("id").values_list("id", flat=True)) or (course.member_id,)
    if member_ids is not None:
        requested_participant_ids = member_ids
        requested_primary_id = member_id if member_id is not None else member_ids[0]
    elif member_id is not None:
        # The legacy single-member input replaces the participant set. Keeping
        # the previous primary member here would silently turn an edit into a
        # group course and can fail against a newly selected coach.
        requested_participant_ids = (member_id,)
        requested_primary_id = member_id
    else:
        requested_participant_ids = current_participant_ids
        requested_primary_id = course.member_id
    target_participant_ids = _member_ids(
        primary_member_id=requested_primary_id,
        participant_ids=requested_participant_ids,
    )
    target_member_id = target_participant_ids[0]
    target_venue_id = venue_id if venue_id is not None else course.venue_id
    coaches = {item.id: item for item in locked_coaches(coach_ids=[course.coach_id, target_coach_id])}
    members = {item.id: item for item in locked_members(member_ids=[*current_participant_ids, *target_participant_ids])}
    venues = {item.id: item for item in locked_venues(venue_ids=[course.venue_id, target_venue_id])}
    coach = _one(coaches, target_coach_id, "coach")
    member = _one(members, target_member_id, "member")
    participants = tuple(_one(members, value, "member") for value in target_participant_ids)
    venue = _one(venues, target_venue_id, "venue")
    now = _now(clock)

    if course.schedule_status != Course.ScheduleStatus.SCHEDULED or now >= course.starts_at:
        raise _not_editable()
    _require_no_training_record(course_id=course.id)
    target_starts = starts_at if starts_at is not None else course.starts_at
    target_ends = ends_at if ends_at is not None else course.ends_at
    _require_schedulable(coach=coach, member=member, venue=venue,
                         starts_at=target_starts, ends_at=target_ends, now=now)
    _require_members(members=participants, coach=coach)
    if has_scheduled_overlap(coach_id=coach.id, member_ids=target_participant_ids, venue_id=venue.id,
                             starts_at=target_starts, ends_at=target_ends,
                             exclude_course_id=course.id):
        raise ConflictError(code="course_time_conflict", message="所选时间段不可用。")
    course.coach = coach
    course.member = member
    course.venue = venue
    course.starts_at = target_starts
    course.ends_at = target_ends
    course.title = target_title
    course.description = target_description
    course.practice_reminder = target_reminder
    course.save(update_fields=[
        "coach", "member", "venue", "starts_at", "ends_at",
        "title", "description", "practice_reminder", "updated_at",
    ])
    _replace_participants(course=course, member_ids=target_participant_ids)
    return course


@transaction.atomic
def cancel_course(*, actor_account_id: int, course_id: int,
                  cancellation_reason: str = "", clock: Clock = timezone.now) -> Course:
    actor, role_codes = _active_actor(actor_account_id)
    courses = {item.id: item for item in locked_courses(course_ids=[course_id])}
    course = _one(courses, course_id, "course")
    participant = None
    if Role.Code.OWNER not in role_codes:
        if Role.Code.MEMBER not in role_codes:
            raise PermissionDenied()
        member_snapshot = member_for_account(account_id=actor.id)
        if member_snapshot is None:
            raise PermissionDenied()
        members = {item.id: item for item in locked_members(member_ids=[member_snapshot.id])}
        member = members.get(member_snapshot.id)
        if member is None or member.account_id != actor.id or member.status != Member.Status.ACTIVE:
            raise PermissionDenied()
        participant = CourseParticipant.objects.select_for_update().filter(
            course_id=course.id,
            member_id=member.id,
        ).first()
        if participant is None and course.member_id == member.id:
            participant, _ = CourseParticipant.objects.get_or_create(
                course_id=course.id,
                member_id=member.id,
            )
        if participant is None:
            raise PermissionDenied()
    now = _now(clock)
    if not isinstance(cancellation_reason, str):
        raise ValidationError(details={"field": "cancellation_reason", "code": "invalid"})
    if course.schedule_status != Course.ScheduleStatus.SCHEDULED or now >= course.starts_at:
        raise _not_editable()
    _require_no_training_record(course_id=course.id)
    if participant is not None:
        if participant.status != CourseParticipant.Status.BOOKED:
            raise ConflictError(code="booking_already_cancelled", message="该预约已经取消。")
        participant.status = CourseParticipant.Status.CANCELLED
        participant.cancelled_at = now
        participant.cancelled_by = actor
        participant.cancellation_reason = cancellation_reason
        participant.save(update_fields=[
            "status", "cancelled_at", "cancelled_by", "cancellation_reason",
        ])
        return course
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = now
    course.cancelled_by = actor
    course.cancellation_reason = cancellation_reason
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by", "cancellation_reason", "updated_at"])
    CourseParticipant.objects.select_for_update().filter(
        course_id=course.id,
        status=CourseParticipant.Status.BOOKED,
    ).update(
        status=CourseParticipant.Status.CANCELLED,
        cancelled_at=now,
        cancelled_by=actor,
        cancellation_reason=cancellation_reason,
    )
    return course
