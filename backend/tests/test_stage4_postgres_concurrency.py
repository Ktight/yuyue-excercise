from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event, Lock
from time import monotonic

import pytest
from django.db import close_old_connections, connection, connections
from django.utils import timezone

import application.commands.people as people_commands
import application.commands.scheduling as scheduling_commands
import application.commands.venues as venue_commands
from application.commands.people import assign_current_coach, set_coach_status, set_member_status, unassign_current_coach
from application.commands.scheduling import cancel_course, create_course, update_course
from application.commands.venues import set_venue_status
from application.errors import ApplicationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def fixed_roles():
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        Role.objects.get_or_create(code=code)


def postgres_only():
    if connection.vendor != "postgresql":
        pytest.skip("requires real PostgreSQL row locks")


def account(mobile, *roles):
    result = UserAccount.objects.create_user(mobile=mobile, password="Stage4-password-42")
    for code in roles:
        AccountRole.objects.create(account=result, role=Role.objects.get(code=code))
    return result


def independent(operation, *, pid_box=None, pid_ready=None):
    close_old_connections()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET statement_timeout = '10000ms'")
            cursor.execute("SET lock_timeout = '10000ms'")
            cursor.execute("SELECT pg_backend_pid()")
            backend_pid = cursor.fetchone()[0]
        if pid_box is not None:
            pid_box["pid"] = backend_pid
        if pid_ready is not None:
            pid_ready.set()
        try:
            value = operation()
            return ("ok", getattr(value, "id", None))
        except ApplicationError as error:
            return ("error", error.code)
    finally:
        connections.close_all()


class PostgresLockGate:
    """Hold the first real selector until PostgreSQL proves the second is blocked."""

    def __init__(self):
        self.held = Event()
        self.release = Event()
        self._mutex = Lock()
        self._calls = 0

    def wrap(self, original):
        def synchronized(**kwargs):
            with self._mutex:
                self._calls += 1
                position = self._calls
            if position == 1:
                rows = original(**kwargs)
                self.held.set()
                assert self.release.wait(timeout=10)
                return rows
            assert self.held.wait(timeout=10)
            return original(**kwargs)
        return synchronized


def assert_postgres_blocked_by(*, blocked_pid, blocker_pid, timeout=10):
    deadline = monotonic() + timeout
    last_blockers = []
    while monotonic() < deadline:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_blocking_pids(%s)", [blocked_pid])
            last_blockers = cursor.fetchone()[0]
        if blocker_pid in last_blockers:
            return
    pytest.fail(
        f"PostgreSQL backend {blocked_pid} was not observed blocked by "
        f"{blocker_pid}; last blockers={last_blockers}"
    )


def run_observed_lock_race(gate, first, second):
    first_pid, second_pid = {}, {}
    first_ready, second_ready = Event(), Event()
    with ThreadPoolExecutor(max_workers=2) as executor:
        first_future = executor.submit(independent, first, pid_box=first_pid, pid_ready=first_ready)
        assert first_ready.wait(timeout=10)
        assert gate.held.wait(timeout=10)
        second_future = executor.submit(independent, second, pid_box=second_pid, pid_ready=second_ready)
        assert second_ready.wait(timeout=10)
        assert first_pid["pid"] != second_pid["pid"]
        try:
            assert_postgres_blocked_by(blocked_pid=second_pid["pid"], blocker_pid=first_pid["pid"])
        finally:
            gate.release.set()
        results = [first_future.result(timeout=20), second_future.result(timeout=20)]
    return results


def held_race(monkeypatch, patches, first, second):
    gate = PostgresLockGate()
    for module, name in patches:
        monkeypatch.setattr(module, name, gate.wrap(getattr(module, name)))
    return run_observed_lock_race(gate, first, second)


def parts(prefix):
    owner1 = account(f"13835{prefix:03d}01", "owner")
    owner2 = account(f"13835{prefix:03d}02", "owner")
    coach = Coach.objects.create(name=f"教练{prefix}")
    member = Member.objects.create(name=f"会员{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"场馆{prefix}", address="地址", status="active")
    return owner1, owner2, coach, member, venue


@pytest.mark.parametrize("shared", ["coach", "member", "venue"])
def test_overlap_waits_on_real_resource_lock_and_has_one_stable_loser(monkeypatch, shared):
    postgres_only()
    owner1, owner2, coach, member, venue = parts({"coach": 1, "member": 2, "venue": 3}[shared])
    coach2 = Coach.objects.create(name="教练乙")
    member2 = Member.objects.create(name="会员乙", current_coach=coach2)
    venue2 = Venue.objects.create(name="场馆乙", address="地址", status="active")
    if shared == "coach":
        other = (coach, Member.objects.create(name="同教练会员", current_coach=coach), venue2)
        lock_name = "locked_coaches"
    elif shared == "member":
        other = (coach, member, venue2)
        # A shared member necessarily has the same valid current coach, which is
        # the earlier lock in the global order and therefore the true wait point.
        lock_name = "locked_coaches"
    else:
        other = (coach2, member2, venue)
        lock_name = "locked_venues"
    starts = timezone.now() + timedelta(hours=2)
    def create(owner, resources):
        return create_course(actor_account_id=owner.id, coach_id=resources[0].id,
                             member_id=resources[1].id, venue_id=resources[2].id,
                             starts_at=starts, ends_at=starts + timedelta(hours=1))
    results = held_race(monkeypatch, [(scheduling_commands, lock_name)],
                        lambda: create(owner1, (coach, member, venue)), lambda: create(owner2, other))
    assert results[0][0] == "ok"
    assert results[1] == ("error", "course_time_conflict")
    assert Course.objects.filter(schedule_status="scheduled").count() == 1


@pytest.mark.parametrize("gap", [timedelta(0), timedelta(hours=1)])
def test_adjacent_and_separated_courses_both_commit_with_different_owners(monkeypatch, gap):
    postgres_only()
    owner1, owner2, coach, member, venue = parts(10 if not gap else 11)
    starts = timezone.now() + timedelta(hours=2)
    first = lambda: create_course(actor_account_id=owner1.id, coach_id=coach.id, member_id=member.id,
                                  venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1))
    second_start = starts + timedelta(hours=1) + gap
    second = lambda: create_course(actor_account_id=owner2.id, coach_id=coach.id, member_id=member.id,
                                   venue_id=venue.id, starts_at=second_start,
                                   ends_at=second_start + timedelta(hours=1))
    results = held_race(monkeypatch, [(scheduling_commands, "locked_coaches")], first, second)
    assert results[0][0] == results[1][0] == "ok"
    assert Course.objects.filter(schedule_status="scheduled").count() == 2


@pytest.mark.parametrize("target", ["old", "new"])
def test_move_vs_create_on_old_or_new_resource_freezes_legal_outcome(monkeypatch, target):
    postgres_only()
    owner1, owner2, old_coach, old_member, old_venue = parts(20 if target == "old" else 21)
    new_coach = Coach.objects.create(name="新教练")
    new_member = Member.objects.create(name="新会员", current_coach=new_coach)
    new_venue = Venue.objects.create(name="新场馆", address="地址", status="active")
    starts = timezone.now() + timedelta(hours=3)
    moving = Course.objects.create(coach=old_coach, member=old_member, venue=old_venue,
                                   starts_at=starts, ends_at=starts + timedelta(hours=1))
    resources = (old_coach, old_member, old_venue) if target == "old" else (new_coach, new_member, new_venue)
    move = lambda: update_course(actor_account_id=owner1.id, course_id=moving.id,
                                 coach_id=new_coach.id, member_id=new_member.id, venue_id=new_venue.id)
    create = lambda: create_course(actor_account_id=owner2.id, coach_id=resources[0].id,
                                   member_id=resources[1].id, venue_id=resources[2].id,
                                   starts_at=starts, ends_at=starts + timedelta(hours=1))
    results = held_race(monkeypatch, [(scheduling_commands, "locked_coaches")], move, create)
    assert results[0][0] == "ok"
    expected_second = ("ok", results[1][1]) if target == "old" else ("error", "course_time_conflict")
    assert results[1] == expected_second
    assert Course.objects.filter(schedule_status="scheduled", starts_at=starts).count() == (2 if target == "old" else 1)


def test_update_vs_update_competing_for_new_resources_has_one_stable_loser(monkeypatch):
    postgres_only()
    owner1, owner2, coach1, member1, venue1 = parts(30)
    coach2 = Coach.objects.create(name="教练二"); member2 = Member.objects.create(name="会员二", current_coach=coach2)
    venue2 = Venue.objects.create(name="场馆二", address="地址", status="active")
    target_coach = Coach.objects.create(name="目标教练")
    target_member = Member.objects.create(name="目标会员", current_coach=target_coach)
    target_venue = Venue.objects.create(name="目标场馆", address="地址", status="active")
    starts = timezone.now() + timedelta(hours=4)
    first = Course.objects.create(coach=coach1, member=member1, venue=venue1,
                                  starts_at=starts, ends_at=starts + timedelta(hours=1))
    second = Course.objects.create(coach=coach2, member=member2, venue=venue2,
                                   starts_at=starts + timedelta(hours=2), ends_at=starts + timedelta(hours=3))
    def move(owner, course):
        return update_course(actor_account_id=owner.id, course_id=course.id, coach_id=target_coach.id,
                             member_id=target_member.id, venue_id=target_venue.id,
                             starts_at=starts, ends_at=starts + timedelta(hours=1))
    results = held_race(monkeypatch, [(scheduling_commands, "locked_coaches")],
                        lambda: move(owner1, first), lambda: move(owner2, second))
    assert results[0][0] == "ok"
    assert results[1] == ("error", "course_time_conflict")
    assert Course.objects.filter(coach=target_coach, starts_at=starts, schedule_status="scheduled").count() == 1


@pytest.mark.parametrize("resource", ["coach", "member", "venue"])
@pytest.mark.parametrize("operation", ["create", "move"])
def test_schedule_vs_disable_has_exact_error_and_valid_final_fact(monkeypatch, resource, operation):
    postgres_only()
    number = 40 + ["coach", "member", "venue"].index(resource) + (10 if operation == "move" else 0)
    owner1, owner2, coach, member, venue = parts(number)
    starts = timezone.now() + timedelta(hours=3)
    if operation == "move":
        old_coach = Coach.objects.create(name="旧教练"); old_member = Member.objects.create(name="旧会员", current_coach=old_coach)
        old_venue = Venue.objects.create(name="旧场馆", address="地址", status="active")
        course = Course.objects.create(coach=old_coach, member=old_member, venue=old_venue,
                                       starts_at=starts, ends_at=starts + timedelta(hours=1))
        schedule = lambda: update_course(actor_account_id=owner1.id, course_id=course.id,
                                         coach_id=coach.id, member_id=member.id, venue_id=venue.id)
    else:
        schedule = lambda: create_course(actor_account_id=owner1.id, coach_id=coach.id, member_id=member.id,
                                         venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1))
    disable = {
        "coach": lambda: set_coach_status(actor_account_id=owner2.id, coach_id=coach.id, status="disabled"),
        "member": lambda: set_member_status(actor_account_id=owner2.id, member_id=member.id, status="disabled"),
        "venue": lambda: set_venue_status(actor_account_id=owner2.id, venue_id=venue.id, status="disabled"),
    }[resource]
    module = people_commands if resource != "venue" else venue_commands
    lock_name = "locked_coaches" if resource == "coach" else "locked_members" if resource == "member" else "locked_venues"
    results = held_race(monkeypatch, [(scheduling_commands, lock_name), (module, lock_name)], schedule, disable)
    assert results[0][0] == "ok"
    assert results[1] == ("error", "unfinished_course_exists")
    assert Course.objects.filter(schedule_status="scheduled").count() == 1
    coach.refresh_from_db(); member.refresh_from_db(); venue.refresh_from_db()
    assert {"coach": coach.status, "member": member.status, "venue": venue.status}[resource] == "active"


@pytest.mark.parametrize("action", ["reassign", "unassign"])
@pytest.mark.parametrize("operation", ["create", "move"])
def test_schedule_vs_assignment_change_has_exact_error_and_matching_final_fact(monkeypatch, action, operation):
    postgres_only()
    owner1 = account(f"138359{1 if action == 'reassign' else 2}{1 if operation == 'create' else 2}01", "owner")
    owner2 = account(f"138359{1 if action == 'reassign' else 2}{1 if operation == 'create' else 2}02", "owner")
    old_account = account(f"138359{1 if action == 'reassign' else 2}{1 if operation == 'create' else 2}03", "coach")
    new_account = account(f"138359{1 if action == 'reassign' else 2}{1 if operation == 'create' else 2}04", "coach")
    member_account = account(f"138359{1 if action == 'reassign' else 2}{1 if operation == 'create' else 2}05", "member")
    old = Coach.objects.create(name="原教练", account=old_account)
    new = Coach.objects.create(name="新教练", account=new_account)
    member = Member.objects.create(name="会员", account=member_account, current_coach=old)
    venue = Venue.objects.create(name="场馆", address="地址", status="active")
    starts = timezone.now() + timedelta(hours=3)
    if operation == "move":
        other_coach = Coach.objects.create(name="移动前教练")
        other_member = Member.objects.create(name="移动前会员", current_coach=other_coach)
        course = Course.objects.create(coach=other_coach, member=other_member, venue=venue,
                                       starts_at=starts, ends_at=starts + timedelta(hours=1))
        schedule = lambda: update_course(actor_account_id=owner1.id, course_id=course.id,
                                         coach_id=old.id, member_id=member.id)
    else:
        schedule = lambda: create_course(actor_account_id=owner1.id, coach_id=old.id, member_id=member.id,
                                         venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1))
    change = (lambda: assign_current_coach(actor_account_id=owner2.id, member_id=member.id, coach_id=new.id)) \
        if action == "reassign" else (lambda: unassign_current_coach(actor_account_id=owner2.id, member_id=member.id))
    # Assignment commands lock the old/new coach before member, so coach is the
    # deterministic shared wait point required by the global type order.
    results = held_race(monkeypatch, [(scheduling_commands, "locked_coaches"), (people_commands, "locked_coaches")],
                        schedule, change)
    assert results[0][0] == "ok"
    assert results[1] == ("error", "unfinished_course_exists")
    member.refresh_from_db()
    assert member.current_coach_id == old.id
    assert Course.objects.filter(member=member, coach=old, schedule_status="scheduled").count() == 1


def test_reverse_id_updates_really_pass_opposite_order_and_finish(monkeypatch):
    postgres_only()
    owner1, owner2, coach1, member1, venue1 = parts(70)
    coach2 = Coach.objects.create(name="教练二"); member2 = Member.objects.create(name="会员二", current_coach=coach2)
    venue2 = Venue.objects.create(name="场馆二", address="地址", status="active")
    now = timezone.now()
    first = Course.objects.create(coach=coach1, member=member1, venue=venue1,
                                  starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3))
    second = Course.objects.create(coach=coach2, member=member2, venue=venue2,
                                   starts_at=now + timedelta(hours=4), ends_at=now + timedelta(hours=5))
    original = scheduling_commands.locked_venues
    supplied = []
    gate = PostgresLockGate()
    gated = gate.wrap(original)
    def observed(*, venue_ids):
        supplied.append(tuple(venue_ids))
        return gated(venue_ids=venue_ids)
    monkeypatch.setattr(scheduling_commands, "locked_venues", observed)
    results = run_observed_lock_race(
        gate,
        lambda: update_course(actor_account_id=owner1.id, course_id=first.id, venue_id=venue2.id),
        lambda: update_course(actor_account_id=owner2.id, course_id=second.id, venue_id=venue1.id),
    )
    assert results[0][0] == results[1][0] == "ok"
    assert {tuple(ids) for ids in supplied} == {(venue1.id, venue2.id), (venue2.id, venue1.id)}


def test_cancel_holds_course_while_create_fails_then_public_retry_succeeds(monkeypatch):
    postgres_only()
    owner1, owner2, coach, member, venue = parts(80)
    starts = timezone.now() + timedelta(hours=2)
    original_course = Course.objects.create(coach=coach, member=member, venue=venue,
                                            starts_at=starts, ends_at=starts + timedelta(hours=1))
    gate = PostgresLockGate()
    monkeypatch.setattr(scheduling_commands, "locked_courses",
                        gate.wrap(scheduling_commands.locked_courses))
    cancel_pid, create_pid = {}, {}
    cancel_ready, create_ready = Event(), Event()
    def replacement_attempt():
        assert gate.held.wait(timeout=10)
        return create_course(actor_account_id=owner2.id, coach_id=coach.id, member_id=member.id,
                             venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1))
    with ThreadPoolExecutor(max_workers=2) as executor:
        cancel_future = executor.submit(
            independent,
            lambda: cancel_course(actor_account_id=owner1.id, course_id=original_course.id),
            pid_box=cancel_pid,
            pid_ready=cancel_ready,
        )
        assert cancel_ready.wait(timeout=10)
        assert gate.held.wait(timeout=10)
        create_future = executor.submit(
            independent, replacement_attempt, pid_box=create_pid, pid_ready=create_ready
        )
        assert create_ready.wait(timeout=10)
        assert cancel_pid["pid"] != create_pid["pid"]
        try:
            create_result = create_future.result(timeout=20)
        finally:
            gate.release.set()
        cancel_result = cancel_future.result(timeout=20)
    assert create_result == ("error", "course_time_conflict")
    assert cancel_result[0] == "ok"
    original_course.refresh_from_db()
    assert original_course.schedule_status == "cancelled"
    retry = create_course(actor_account_id=owner2.id, coach_id=coach.id, member_id=member.id,
                          venue_id=venue.id, starts_at=starts, ends_at=starts + timedelta(hours=1))
    assert retry.schedule_status == "scheduled"
    assert Course.objects.filter(schedule_status="scheduled", starts_at=starts).count() == 1
