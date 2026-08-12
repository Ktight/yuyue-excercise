from datetime import timedelta

import pytest
from django.db import IntegrityError, connection
from django.utils import timezone

import application.commands.scheduling as scheduling_commands
from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.commands.scheduling import cancel_course, create_course, update_course
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def _account(mobile: str, *roles: str, active: bool = True) -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile)
    if not active:
        account.status = UserAccount.Status.DISABLED
        account.save(update_fields=["status"])
    for code in roles:
        role, _ = Role.objects.get_or_create(code=code)
        AccountRole.objects.create(account=account, role=role)
    return account


def _parts():
    owner = _account("13800003200", Role.Code.OWNER)
    coach = Coach.objects.create(name="教练", status=Coach.Status.ACTIVE)
    member = Member.objects.create(name="会员", current_coach=coach, status=Member.Status.ACTIVE)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    return owner, coach, member, venue, now


def _create(owner, coach, member, venue, now, *, start_delta=timedelta(hours=1)):
    starts = now + start_delta
    return create_course(
        actor_account_id=owner.id,
        coach_id=coach.id,
        member_id=member.id,
        venue_id=venue.id,
        starts_at=starts,
        ends_at=starts + timedelta(hours=1),
        clock=lambda: now,
    )


def test_owner_creates_updates_and_cancels_a_normal_course() -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    assert course.schedule_status == Course.ScheduleStatus.SCHEDULED
    assert (course.cancelled_at, course.cancelled_by_id, course.cancellation_reason) == (None, None, "")

    expected_starts = course.starts_at + timedelta(hours=2)
    expected_ends = course.ends_at + timedelta(hours=2)
    updated = update_course(
        actor_account_id=owner.id,
        course_id=course.id,
        starts_at=expected_starts,
        ends_at=expected_ends,
        clock=lambda: now,
    )
    assert (updated.starts_at, updated.ends_at) == (expected_starts, expected_ends)

    cancelled = cancel_course(
        actor_account_id=owner.id,
        course_id=course.id,
        cancellation_reason="临时有事",
        clock=lambda: now,
    )
    assert cancelled.schedule_status == Course.ScheduleStatus.CANCELLED
    assert cancelled.cancelled_at == now
    assert cancelled.cancelled_by_id == owner.id
    assert cancelled.cancellation_reason == "临时有事"


@pytest.mark.parametrize("role", [Role.Code.COACH, Role.Code.MEMBER])
def test_non_owner_cannot_create_course(role) -> None:
    owner, coach, member, venue, now = _parts()
    actor = _account(f"1390000320{1 if role == Role.Code.COACH else 2}", role)
    with pytest.raises(PermissionDenied):
        _create(actor, coach, member, venue, now)
    assert Course.objects.count() == 0


def test_owner_plus_coach_can_create_through_owner_branch() -> None:
    owner, coach, member, venue, now = _parts()
    coach_role, _ = Role.objects.get_or_create(code=Role.Code.COACH)
    AccountRole.objects.create(account=owner, role=coach_role)
    assert _create(owner, coach, member, venue, now).pk is not None


@pytest.mark.parametrize("resource", ["coach", "member", "venue"])
def test_create_rejects_each_inactive_resource_and_rolls_back(resource) -> None:
    owner, coach, member, venue, now = _parts()
    target = {"coach": coach, "member": member, "venue": venue}[resource]
    target.status = "disabled"
    target.save(update_fields=["status"])
    with pytest.raises(ConflictError) as exc_info:
        _create(owner, coach, member, venue, now)
    assert exc_info.value.code == "course_resource_inactive"
    assert Course.objects.count() == 0


def test_create_rejects_past_invalid_assignment_and_missing_resources() -> None:
    owner, coach, member, venue, now = _parts()
    with pytest.raises(ValidationError) as exc_info:
        _create(owner, coach, member, venue, now, start_delta=-timedelta(seconds=1))
    assert exc_info.value.code == "invalid_course_time"
    member.current_coach = None
    member.save(update_fields=["current_coach"])
    with pytest.raises(ConflictError) as exc_info:
        _create(owner, coach, member, venue, now)
    assert exc_info.value.code == "member_assignment_mismatch"
    with pytest.raises(NotFoundError):
        create_course(actor_account_id=owner.id, coach_id=999999, member_id=member.id, venue_id=venue.id,
                      starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2), clock=lambda: now)
    assert Course.objects.count() == 0


@pytest.mark.parametrize("kind", ["coach", "member", "venue"])
def test_three_resource_overlap_rejected_but_touching_and_cancelled_release(kind) -> None:
    owner, coach, member, venue, now = _parts()
    existing = _create(owner, coach, member, venue, now)
    coach2 = Coach.objects.create(name="教练2")
    member2 = Member.objects.create(name="会员2", current_coach=coach2)
    venue2 = Venue.objects.create(name="场馆2", address="地址2", status=Venue.Status.ACTIVE)
    if kind == "coach":
        selected = (coach, Member.objects.create(name="会员3", current_coach=coach), venue2)
    elif kind == "member":
        member.current_coach = coach2
        member.save(update_fields=["current_coach"])
        selected = (coach2, member, venue2)
    else:
        selected = (coach2, member2, venue)
    with pytest.raises(ConflictError) as exc_info:
        create_course(actor_account_id=owner.id, coach_id=selected[0].id, member_id=selected[1].id,
                      venue_id=selected[2].id, starts_at=existing.starts_at + timedelta(minutes=30),
                      ends_at=existing.ends_at + timedelta(minutes=30), clock=lambda: now)
    assert exc_info.value.code == "course_time_conflict"

    member.current_coach = coach
    member.save(update_fields=["current_coach"])

    touching = create_course(actor_account_id=owner.id, coach_id=coach.id, member_id=member.id,
                             venue_id=venue.id, starts_at=existing.ends_at,
                             ends_at=existing.ends_at + timedelta(hours=1), clock=lambda: now)
    assert touching.pk
    cancel_course(actor_account_id=owner.id, course_id=existing.id, cancellation_reason="", clock=lambda: now)
    replacement = create_course(actor_account_id=owner.id, coach_id=coach.id, member_id=member.id,
                                venue_id=venue.id, starts_at=existing.starts_at,
                                ends_at=existing.ends_at, clock=lambda: now)
    assert replacement.pk


def test_update_locks_old_and_new_resources_revalidates_and_excludes_self() -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    new_coach = Coach.objects.create(name="新教练")
    new_member = Member.objects.create(name="新会员", current_coach=new_coach)
    new_venue = Venue.objects.create(name="新场馆", address="新地址", status=Venue.Status.ACTIVE)
    result = update_course(actor_account_id=owner.id, course_id=course.id,
                           coach_id=new_coach.id, member_id=new_member.id, venue_id=new_venue.id,
                           starts_at=course.starts_at, ends_at=course.ends_at, clock=lambda: now)
    assert (result.coach_id, result.member_id, result.venue_id) == (new_coach.id, new_member.id, new_venue.id)


def test_update_and_cancel_reject_started_or_cancelled_without_partial_write() -> None:
    owner, coach, member, venue, now = _parts()
    starts = now - timedelta(minutes=1)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=starts,
                                   ends_at=now + timedelta(hours=1))
    original = course.starts_at
    for operation in (
        lambda: update_course(actor_account_id=owner.id, course_id=course.id,
                              starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3), clock=lambda: now),
        lambda: cancel_course(actor_account_id=owner.id, course_id=course.id, cancellation_reason="", clock=lambda: now),
    ):
        with pytest.raises(ConflictError) as exc_info:
            operation()
        assert exc_info.value.code == "course_not_editable"
    course.refresh_from_db()
    assert course.starts_at == original and course.schedule_status == Course.ScheduleStatus.SCHEDULED

    future = _create(owner, coach, member, venue, now, start_delta=timedelta(hours=3))
    cancel_course(actor_account_id=owner.id, course_id=future.id, cancellation_reason="", clock=lambda: now)
    with pytest.raises(ConflictError) as exc_info:
        cancel_course(actor_account_id=owner.id, course_id=future.id, cancellation_reason="", clock=lambda: now)
    assert exc_info.value.code == "course_not_editable"


@pytest.mark.parametrize("shared_resource", ["coach", "member", "venue"])
def test_update_rejects_each_single_resource_conflict_and_rolls_back(shared_resource) -> None:
    owner, old_coach, old_member, old_venue, now = _parts()
    course = _create(owner, old_coach, old_member, old_venue, now)
    target_start = now + timedelta(hours=5)
    target_end = target_start + timedelta(hours=1)
    conflict_coach = Coach.objects.create(name="冲突教练")
    conflict_member = Member.objects.create(name="冲突会员", current_coach=conflict_coach)
    conflict_venue = Venue.objects.create(name="冲突场馆", address="冲突地址", status=Venue.Status.ACTIVE)
    Course.objects.create(coach=conflict_coach, member=conflict_member, venue=conflict_venue,
                          starts_at=target_start, ends_at=target_end)
    new_coach = Coach.objects.create(name="目标教练")
    new_member = Member.objects.create(name="目标会员", current_coach=new_coach)
    new_venue = Venue.objects.create(name="目标场馆", address="目标地址", status=Venue.Status.ACTIVE)
    if shared_resource == "coach":
        new_coach = conflict_coach
        new_member.current_coach = new_coach
        new_member.save(update_fields=["current_coach"])
    elif shared_resource == "member":
        new_member = conflict_member
        new_member.current_coach = new_coach
        new_member.save(update_fields=["current_coach"])
    else:
        new_venue = conflict_venue
    original = (course.coach_id, course.member_id, course.venue_id, course.starts_at, course.ends_at)
    with pytest.raises(ConflictError) as exc_info:
        update_course(actor_account_id=owner.id, course_id=course.id,
                      coach_id=new_coach.id, member_id=new_member.id, venue_id=new_venue.id,
                      starts_at=target_start + timedelta(minutes=15),
                      ends_at=target_end + timedelta(minutes=15), clock=lambda: now)
    assert exc_info.value.code == "course_time_conflict"
    course.refresh_from_db()
    assert (course.coach_id, course.member_id, course.venue_id, course.starts_at, course.ends_at) == original


def test_update_excludes_itself_and_allows_half_open_touching_boundary() -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    unchanged = update_course(actor_account_id=owner.id, course_id=course.id,
                              starts_at=course.starts_at, ends_at=course.ends_at, clock=lambda: now)
    assert unchanged.id == course.id
    assert (unchanged.cancelled_at, unchanged.cancelled_by_id, unchanged.cancellation_reason) == (None, None, "")
    later = Course.objects.create(coach=coach, member=member, venue=venue,
                                  starts_at=now + timedelta(hours=4), ends_at=now + timedelta(hours=5))
    touched = update_course(actor_account_id=owner.id, course_id=course.id,
                            starts_at=later.ends_at, ends_at=later.ends_at + timedelta(hours=1), clock=lambda: now)
    assert touched.starts_at == later.ends_at


def test_cancelled_course_cannot_be_updated_and_all_fields_remain_unchanged() -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    cancel_course(actor_account_id=owner.id, course_id=course.id,
                  cancellation_reason="取消", clock=lambda: now)
    course.refresh_from_db()
    original = (course.coach_id, course.member_id, course.venue_id, course.starts_at, course.ends_at,
                course.schedule_status, course.cancelled_at, course.cancelled_by_id, course.cancellation_reason)
    with pytest.raises(ConflictError) as exc_info:
        update_course(actor_account_id=owner.id, course_id=course.id,
                      starts_at=course.starts_at + timedelta(hours=3),
                      ends_at=course.ends_at + timedelta(hours=3), clock=lambda: now)
    assert exc_info.value.code == "course_not_editable"
    course.refresh_from_db()
    assert (course.coach_id, course.member_id, course.venue_id, course.starts_at, course.ends_at,
            course.schedule_status, course.cancelled_at, course.cancelled_by_id, course.cancellation_reason) == original


def test_public_commands_use_fixed_real_selector_lock_order_and_update_old_new_sets(monkeypatch) -> None:
    owner = _account("13800003240", Role.Code.OWNER)
    now = timezone.now()
    new_coach = Coach.objects.create(name="新教练")
    new_member = Member.objects.create(name="新会员", current_coach=new_coach)
    new_venue = Venue.objects.create(name="新场馆", address="新地址", status=Venue.Status.ACTIVE)
    coach = Coach.objects.create(name="旧教练")
    member = Member.objects.create(name="旧会员", current_coach=coach)
    venue = Venue.objects.create(name="旧场馆", address="旧地址", status=Venue.Status.ACTIVE)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2))
    events = []

    def wrap(name, original):
        def observed(**kwargs):
            assert connection.in_atomic_block
            ids = tuple(next(iter(kwargs.values())))
            rows = original(**kwargs)
            events.append((name, ids, tuple(row.id for row in rows)))
            return rows
        return observed

    for name in ("locked_accounts", "locked_courses", "locked_coaches", "locked_members", "locked_venues"):
        monkeypatch.setattr(scheduling_commands, name, wrap(name, getattr(scheduling_commands, name)))
    update_course(actor_account_id=owner.id, course_id=course.id,
                  coach_id=new_coach.id, member_id=new_member.id, venue_id=new_venue.id,
                  clock=lambda: events.append(("clock", (), ())) or now)
    assert [name for name, _, _ in events] == [
        "locked_accounts", "locked_courses", "locked_coaches", "locked_members", "locked_venues", "clock"
    ]
    assert set(events[2][1]) == {coach.id, new_coach.id}
    assert set(events[3][1]) == {member.id, new_member.id}
    assert set(events[4][1]) == {venue.id, new_venue.id}
    assert events[2][2] == tuple(sorted((coach.id, new_coach.id)))
    assert events[3][2] == tuple(sorted((member.id, new_member.id)))
    assert events[4][2] == tuple(sorted((venue.id, new_venue.id)))


@pytest.mark.parametrize("operation", ["create", "update", "cancel"])
def test_clock_is_sampled_after_locks_and_rejects_course_that_became_started(operation, monkeypatch) -> None:
    owner, coach, member, venue, now = _parts()
    starts = now + timedelta(minutes=1)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=starts, ends_at=starts + timedelta(hours=1))
    events = []

    def observe(name, original):
        def wrapped(**kwargs):
            events.append(name)
            return original(**kwargs)
        return wrapped

    names = ["locked_accounts", "locked_coaches", "locked_members", "locked_venues"]
    if operation != "create":
        names.insert(1, "locked_courses")
    for name in names:
        monkeypatch.setattr(scheduling_commands, name, observe(name, getattr(scheduling_commands, name)))
    clock = lambda: events.append("clock") or starts + timedelta(microseconds=1)
    with pytest.raises((ValidationError, ConflictError)) as exc_info:
        if operation == "create":
            create_course(actor_account_id=owner.id, coach_id=coach.id, member_id=member.id,
                          venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1), clock=clock)
        elif operation == "update":
            update_course(actor_account_id=owner.id, course_id=course.id, clock=clock)
        else:
            cancel_course(actor_account_id=owner.id, course_id=course.id, clock=clock)
    assert events[-1] == "clock"
    assert events == {
        "create": ["locked_accounts", "locked_coaches", "locked_members", "locked_venues", "clock"],
        "update": ["locked_accounts", "locked_courses", "locked_coaches", "locked_members", "locked_venues", "clock"],
        "cancel": ["locked_accounts", "locked_courses", "clock"],
    }[operation]
    assert exc_info.value.code in {"invalid_course_time", "course_not_editable"}


@pytest.mark.parametrize("change", ["account", "role", "coach", "member", "venue", "assignment", "course_status"])
def test_commands_revalidate_facts_observed_after_real_locks(change, monkeypatch) -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    expected = "permission_denied" if change in {"account", "role"} else (
        "member_assignment_mismatch" if change == "assignment" else (
            "course_not_editable" if change == "course_status" else "course_resource_inactive"
        )
    )
    if change in {"account", "role"}:
        original = scheduling_commands.locked_accounts
        def changed_accounts(**kwargs):
            rows = original(**kwargs)
            if change == "account":
                UserAccount.objects.filter(id=owner.id).update(status=UserAccount.Status.DISABLED)
                rows[0].refresh_from_db()
            else:
                AccountRole.objects.filter(account=owner, role__code=Role.Code.OWNER).delete()
            return rows
        monkeypatch.setattr(scheduling_commands, "locked_accounts", changed_accounts)
    elif change == "course_status":
        original = scheduling_commands.locked_courses
        def changed_courses(**kwargs):
            rows = original(**kwargs)
            Course.objects.filter(id=course.id).update(schedule_status=Course.ScheduleStatus.CANCELLED,
                                                       cancelled_at=now, cancelled_by=owner)
            rows[0].refresh_from_db()
            return rows
        monkeypatch.setattr(scheduling_commands, "locked_courses", changed_courses)
    else:
        selector_name = {"coach": "locked_coaches", "member": "locked_members", "venue": "locked_venues",
                         "assignment": "locked_members"}[change]
        original = getattr(scheduling_commands, selector_name)
        def changed_resources(**kwargs):
            rows = original(**kwargs)
            if change == "assignment":
                Member.objects.filter(id=member.id).update(current_coach=None)
            else:
                type(rows[0]).objects.filter(id=rows[0].id).update(status="disabled")
            for row in rows:
                row.refresh_from_db()
            return rows
        monkeypatch.setattr(scheduling_commands, selector_name, changed_resources)
    with pytest.raises((PermissionDenied, ConflictError)) as exc_info:
        update_course(actor_account_id=owner.id, course_id=course.id, clock=lambda: now)
    assert exc_info.value.code == expected
    course.refresh_from_db()
    assert course.schedule_status == Course.ScheduleStatus.SCHEDULED or change == "course_status"


@pytest.mark.parametrize("operation", ["update", "cancel"])
@pytest.mark.parametrize("actor_kind", ["owner", "owner_coach", "coach", "member"])
def test_update_and_cancel_authorization_for_all_supported_actor_branches(operation, actor_kind) -> None:
    owner, coach, member, venue, now = _parts()
    course = _create(owner, coach, member, venue, now)
    actor = owner
    if actor_kind == "owner_coach":
        role, _ = Role.objects.get_or_create(code=Role.Code.COACH)
        AccountRole.objects.create(account=owner, role=role)
    elif actor_kind == "coach":
        actor = _account("13900003231", Role.Code.COACH)
    elif actor_kind == "member":
        actor = _account("13900003232", Role.Code.MEMBER)
    call = (lambda: update_course(actor_account_id=actor.id, course_id=course.id, clock=lambda: now)) if operation == "update" else (
        lambda: cancel_course(actor_account_id=actor.id, course_id=course.id, clock=lambda: now)
    )
    if actor_kind in {"owner", "owner_coach"}:
        assert call().id == course.id
    else:
        with pytest.raises(PermissionDenied):
            call()


def test_unknown_integrity_errors_escape_unchanged_and_roll_back(monkeypatch) -> None:
    owner, coach, member, venue, now = _parts()
    original = scheduling_commands.has_scheduled_overlap
    error = IntegrityError("unknown database failure")
    def failure(**kwargs):
        assert original is not None
        raise error
    monkeypatch.setattr(scheduling_commands, "has_scheduled_overlap", failure)
    with pytest.raises(IntegrityError) as exc_info:
        _create(owner, coach, member, venue, now)
    assert exc_info.value is error
    assert Course.objects.count() == 0
