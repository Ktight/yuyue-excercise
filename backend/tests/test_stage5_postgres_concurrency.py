from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event
from time import monotonic

import pytest
from django.db import close_old_connections, connection, connections, transaction
from django.utils import timezone

from application.commands.training import add_training_record_media, create_training_record
from application.commands.scheduling import cancel_course, update_course
from application.commands.accounts import set_account_status
from application.commands.people import set_coach_status
from application.errors import ApplicationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.training.selectors import locked_training_record_media, locked_training_records
from apps.venues.models import Venue
import application.commands.scheduling as scheduling_commands
import application.commands.training as training_commands
import application.commands.accounts as accounts_commands
import application.commands.people as people_commands
from application.commands.training import reorder_training_record_media, request_delete_media

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def fixed_roles():
    for code in Role.Code.values:
        Role.objects.get_or_create(code=code)


def postgres_only():
    if connection.vendor != "postgresql": pytest.skip("requires PostgreSQL")


def account(mobile, *roles):
    value = UserAccount.objects.create_user(mobile=mobile, password="Stage5-concurrency-42")
    for code in roles: AccountRole.objects.create(account=value, role=Role.objects.get(code=code))
    return value


def facts(prefix=1):
    actor = account(f"13543{prefix:05d}", "coach")
    coach = Coach.objects.create(account=actor, name="coach")
    member = Member.objects.create(name="member", current_coach=coach)
    venue = Venue.objects.create(name="venue", address="address", status="active")
    start = timezone.now() - timedelta(minutes=1)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=start, ends_at=start + timedelta(hours=1))
    return actor, course


def independent(operation, pid, ready):
    close_old_connections()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET lock_timeout='8s'"); cursor.execute("SET statement_timeout='10s'")
            cursor.execute("SELECT pg_backend_pid()"); pid.append(cursor.fetchone()[0])
        ready.set()
        try:
            value = operation()
            if isinstance(value, tuple):
                payload = tuple(item.id if hasattr(item, "id") else item for item in value)
            else:
                payload = getattr(value, "id", value)
            return ("ok", payload)
        except ApplicationError as error: return ("error", error.code)
    finally: connections.close_all()


def assert_blocked(blocked, blocker):
    deadline = monotonic() + 8
    while monotonic() < deadline:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_blocking_pids(%s)", [blocked])
            if blocker in cursor.fetchone()[0]: return
    pytest.fail("real PostgreSQL blocker was not observed")


class RealSelectorGate:
    def __init__(self): self.held, self.release = Event(), Event()
    def wrap(self, real):
        def selector(*args, **kwargs):
            rows = real(*args, **kwargs)
            self.held.set()
            assert self.release.wait(8)
            return rows
        return selector


def observed_race(first, second, gate):
    p1, p2, r1, r2 = [], [], Event(), Event()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(independent, first, p1, r1); assert r1.wait(8); assert gate.held.wait(8)
        b = pool.submit(independent, second, p2, r2); assert r2.wait(8)
        assert p1[0] != p2[0]; assert_blocked(p2[0], p1[0]); gate.release.set()
        return a.result(15), b.result(15)


def content():
    return dict(action_teaching="work", exercise_rationale="", diet_guidance="",
                completion_notes="", follow_up_advice="")


def test_same_course_public_creates_really_compete_on_the_command_course_lock(monkeypatch):
    postgres_only(); actor, course = facts(1)
    gate = RealSelectorGate()
    monkeypatch.setattr(training_commands, "locked_courses", gate.wrap(training_commands.locked_courses))
    create = lambda: create_training_record(actor_account_id=actor.id, course_id=course.id, **content())
    results = observed_race(create, create, gate)
    assert sum(result[0] == "ok" for result in results) == 1
    assert ("error", "training_record_already_exists") in results
    records = tuple(TrainingRecord.objects.filter(course=course))
    assert len(records) == 1
    assert records[0].action_teaching == "work"


@pytest.mark.parametrize("operation", ["add", "sort", "delete"])
def test_public_media_command_reaches_real_target_row_lock(operation):
    postgres_only(); actor, course = facts(10 + ["add", "sort", "delete"].index(operation))
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    existing = TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key="old",
                                                   original_filename="old", file_size=1, uploaded_by=actor)
    before = [(existing.id, "old", 0)]
    held, release, holder_pid, writer_pid = Event(), Event(), [], []; holder_ready, writer_ready = Event(), Event()
    def holder():
        with transaction.atomic():
            rows = locked_training_records(record_ids=[record.id]) if operation == "add" else locked_training_record_media(media_ids=[existing.id])
            assert rows; held.set(); assert release.wait(8)
    def writer():
        if operation == "add":
            return add_training_record_media(actor_account_id=actor.id, record_id=record.id, media_type="image",
                                             storage_key="new", original_filename="new", file_size=2)
        if operation == "sort":
            return reorder_training_record_media(actor_account_id=actor.id, record_id=record.id, media_ids=[existing.id])
        return request_delete_media(actor_account_id=actor.id, record_id=record.id,
                                    media_id=existing.id, storage=storage)
    storage = Storage()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(independent, holder, holder_pid, holder_ready); assert holder_ready.wait(8); assert held.wait(8)
        b = pool.submit(independent, writer, writer_pid, writer_ready); assert writer_ready.wait(8)
        assert holder_pid[0] != writer_pid[0]; assert_blocked(writer_pid[0], holder_pid[0]); release.set()
        assert a.result(15)[0] == "ok"; result = b.result(15)
    current = list(record.media_items.order_by("id").values_list("id", "storage_key", "sort_order"))
    if operation == "add":
        assert result[0] == "ok"
        assert current == [*before, (result[1], "new", 0)]
    elif operation == "sort":
        assert result == ("ok", (existing.id,))
        assert current == before
    else:
        assert result == ("error", "media_storage_unavailable")
        assert current == before
        assert storage.calls == []


def test_reverse_media_selector_inputs_block_and_return_same_ascending_ids_without_deadlock():
    postgres_only(); actor, course = facts(20)
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    items = [TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key=str(i),
             original_filename=str(i), file_size=1, uploaded_by=actor) for i in range(2)]
    held, release, p1, p2, r1, r2 = Event(), Event(), [], [], Event(), Event()
    def select(ids, gate=False):
        with transaction.atomic():
            rows = locked_training_record_media(media_ids=ids)
            if gate: held.set(); assert release.wait(8)
            return tuple(row.id for row in rows)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(independent, lambda: select([items[0].id, items[1].id], True), p1, r1); assert r1.wait(8); assert held.wait(8)
        b = pool.submit(independent, lambda: select([items[1].id, items[0].id, items[1].id]), p2, r2); assert r2.wait(8)
        assert_blocked(p2[0], p1[0]); release.set()
        first_result, second_result = a.result(15), b.result(15)
        expected = (items[0].id, items[1].id)
        assert first_result == ("ok", expected)
        assert second_result == ("ok", expected)
    assert list(TrainingRecordMedia.objects.filter(record=record).order_by("id").values_list("id", flat=True)) == [items[0].id, items[1].id]


@pytest.mark.parametrize("transition", ["cancel", "update"])
@pytest.mark.parametrize("first", ["record", "transition"])
def test_record_create_vs_course_transition_has_exact_serial_outcome(monkeypatch, transition, first):
    postgres_only()
    coach_actor, course = facts(30 + (1 if transition == "update" else 0) + (2 if first == "transition" else 0))
    original_coach_id = course.coach_id
    owner = account(f"135439{course.id:04d}", "owner")
    new_actor = account(f"135438{course.id:04d}", "coach")
    new_coach = Coach.objects.create(account=new_actor, name="new coach")
    new_member = Member.objects.create(name="new member", current_coach=new_coach)
    gate = RealSelectorGate()
    module = training_commands if first == "record" else scheduling_commands
    monkeypatch.setattr(module, "locked_courses", gate.wrap(module.locked_courses))
    record_op = lambda: create_training_record(actor_account_id=coach_actor.id, course_id=course.id, **content())
    if transition == "cancel":
        transition_op = lambda: cancel_course(actor_account_id=owner.id, course_id=course.id,
                                               clock=lambda: course.starts_at - timedelta(minutes=1))
    else:
        transition_op = lambda: update_course(actor_account_id=owner.id, course_id=course.id,
                                               coach_id=new_coach.id, member_id=new_member.id,
                                               clock=lambda: course.starts_at - timedelta(minutes=1))
    results = observed_race(record_op if first == "record" else transition_op,
                            transition_op if first == "record" else record_op, gate)
    course.refresh_from_db()
    if first == "record":
        assert results[0][0] == "ok"
        assert results[1] == ("error", "course_not_editable")
        assert course.schedule_status == "scheduled"
        assert course.coach_id == original_coach_id
        assert TrainingRecord.objects.filter(course=course).count() == 1
    elif transition == "cancel":
        assert results[0][0] == "ok"
        assert results[1] == ("error", "course_cancelled")
        assert course.schedule_status == "cancelled"
        assert not TrainingRecord.objects.filter(course=course).exists()
    else:
        assert results[0][0] == "ok"
        assert results[1] == ("error", "permission_denied")
        assert course.coach_id == new_coach.id and course.member_id == new_member.id
        assert not TrainingRecord.objects.filter(course=course).exists()


class Storage:
    def __init__(self): self.calls = []
    def delete(self, *, storage_key): self.calls.append(storage_key)


@pytest.mark.parametrize("target", ["account", "coach"])
@pytest.mark.parametrize("operation", ["add", "sort", "delete"])
@pytest.mark.parametrize("first", ["media", "disable"])
def test_media_write_vs_disable_matrix_has_exact_results_and_facts(
    monkeypatch, target, operation, first
):
    postgres_only(); actor, course = facts(50 + (5 if target == "coach" else 0))
    owner = account(f"135437{course.id:04d}", "owner")
    if target == "coach":
        course.starts_at = timezone.now() - timedelta(hours=2)
        course.ends_at = timezone.now() - timedelta(hours=1)
        course.save(update_fields=["starts_at", "ends_at"])
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    items = [TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key=str(i),
             original_filename=str(i), file_size=1, uploaded_by=actor, sort_order=i) for i in range(2)]
    storage = Storage()
    def media_op():
        if operation == "add":
            return add_training_record_media(actor_account_id=actor.id, record_id=record.id,
                media_type="image", storage_key="new", original_filename="new", file_size=2)
        if operation == "sort":
            return reorder_training_record_media(actor_account_id=actor.id, record_id=record.id,
                                                  media_ids=[items[1].id, items[0].id])
        return request_delete_media(actor_account_id=actor.id, record_id=record.id,
                                    media_id=items[0].id, storage=storage)
    disable_op = (lambda: set_account_status(actor_account_id=owner.id, account_id=actor.id, status="disabled")) \
        if target == "account" else (lambda: set_coach_status(actor_account_id=owner.id, coach_id=course.coach_id, status="disabled"))
    gate = RealSelectorGate()
    if first == "media":
        name = "locked_accounts" if target == "account" else "locked_coaches"
        monkeypatch.setattr(training_commands, name, gate.wrap(getattr(training_commands, name)))
        results = observed_race(media_op, disable_op, gate)
    else:
        module, name = (accounts_commands, "_locked_accounts") if target == "account" else (people_commands, "locked_coaches")
        monkeypatch.setattr(module, name, gate.wrap(getattr(module, name)))
        results = observed_race(disable_op, media_op, gate)
    record.refresh_from_db(); current = list(record.media_items.order_by("id").values_list("storage_key", "sort_order"))
    actor.refresh_from_db(); course.coach.refresh_from_db()
    assert storage.calls == []
    if first == "media":
        assert results[1][0] == "ok"
        if operation == "add":
            assert results[0][0] == "ok"
            assert current == [("0", 0), ("1", 1), ("new", 0)]
        elif operation == "sort":
            assert results[0] == ("ok", (items[1].id, items[0].id))
            assert current == [("0", 1), ("1", 0)]
        else:
            assert results[0] == ("error", "media_storage_unavailable")
            assert current == [("0", 0), ("1", 1)]
    else:
        assert results[0][0] == "ok"
        assert results[1] == ("error", "permission_denied" if target == "account" else "profile_inactive")
        assert current == [("0", 0), ("1", 1)]
    if target == "account":
        assert actor.status == UserAccount.Status.DISABLED
    else:
        assert course.coach.status == Coach.Status.DISABLED
    if operation == "delete": assert ("0", 0) in current


@pytest.mark.parametrize("pair", ["add_add", "sort_sort", "sort_delete", "delete_delete"])
def test_same_course_public_media_commands_block_on_real_account_and_have_exact_final_fact(monkeypatch, pair):
    postgres_only(); actor, course = facts(70)
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    items = [TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key=str(i),
             original_filename=str(i), file_size=1, uploaded_by=actor, sort_order=i) for i in range(3)]
    first_storage, second_storage = Storage(), Storage()
    def add_key(key):
        return lambda: add_training_record_media(actor_account_id=actor.id, record_id=record.id,
            media_type="image", storage_key=key, original_filename=key, file_size=1)
    first_order = [items[2].id, items[1].id, items[0].id]
    second_order = [items[1].id, items[0].id, items[2].id]
    sort1 = lambda: reorder_training_record_media(actor_account_id=actor.id, record_id=record.id, media_ids=first_order)
    sort2 = lambda: reorder_training_record_media(actor_account_id=actor.id, record_id=record.id, media_ids=second_order)
    delete1 = lambda: request_delete_media(actor_account_id=actor.id, record_id=record.id, media_id=items[0].id, storage=first_storage)
    delete2 = lambda: request_delete_media(actor_account_id=actor.id, record_id=record.id, media_id=items[1].id, storage=second_storage)
    operations = {
        "add_add": (add_key("new-a"), add_key("new-b")),
        "sort_sort": (sort1, sort2),
        "sort_delete": (sort1, delete2),
        "delete_delete": (delete1, delete2),
    }[pair]
    gate = RealSelectorGate()
    monkeypatch.setattr(training_commands, "locked_accounts", gate.wrap(training_commands.locked_accounts))
    results = observed_race(*operations, gate)
    assert first_storage.calls == second_storage.calls == []
    current = tuple(
        record.media_items.order_by("id")
        .values_list("id", "storage_key", "sort_order")
    )
    if pair == "add_add":
        assert results[0][0] == results[1][0] == "ok"
        expected = tuple(sorted([
            (items[0].id, "0", 0),
            (items[1].id, "1", 1),
            (items[2].id, "2", 2),
            (results[0][1], "new-a", 0),
            (results[1][1], "new-b", 0),
        ]))
        assert len(current) == 5
        assert current == expected
    elif pair == "sort_sort":
        assert results[0] == ("ok", tuple(first_order))
        assert results[1] == ("ok", tuple(second_order))
        assert len(current) == 3
        assert current == (
            (items[0].id, "0", 1),
            (items[1].id, "1", 0),
            (items[2].id, "2", 2),
        )
    elif pair == "sort_delete":
        assert results[0] == ("ok", tuple(first_order))
        assert results[1] == ("error", "media_storage_unavailable")
        assert len(current) == 3
        assert current == (
            (items[0].id, "0", 2),
            (items[1].id, "1", 1),
            (items[2].id, "2", 0),
        )
    else:
        assert results == (("error", "media_storage_unavailable"), ("error", "media_storage_unavailable"))
        assert len(current) == 3
        assert current == (
            (items[0].id, "0", 0),
            (items[1].id, "1", 1),
            (items[2].id, "2", 2),
        )
