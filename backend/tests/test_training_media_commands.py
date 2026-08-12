from datetime import timedelta

import pytest
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

import application.commands.training as training_commands
from application.commands.training import (
    add_training_record_media,
    reorder_training_record_media,
    request_delete_media,
    validate_training_record_media_upload,
)
from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.training.selectors import locked_training_record_media
from apps.venues.models import Venue

pytestmark = pytest.mark.django_db


class ObservableStorage:
    def __init__(self): self.deleted_keys = []
    def delete(self, *, storage_key): self.deleted_keys.append(storage_key)


@pytest.fixture(autouse=True)
def roles():
    for code in Role.Code.values: Role.objects.get_or_create(code=code)


def account(mobile, *roles, status=UserAccount.Status.ACTIVE):
    result = UserAccount.objects.create_user(mobile=mobile, password="Media-password-42", status=status)
    for code in roles: AccountRole.objects.create(account=result, role=Role.objects.get(code=code))
    return result


def context(prefix=1, *, coach_status=Coach.Status.ACTIVE):
    actor = account(f"138410{prefix:05d}", Role.Code.COACH)
    coach = Coach.objects.create(account=actor, name=f"coach-{prefix}", status=coach_status)
    member = Member.objects.create(name=f"member-{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"venue-{prefix}", address="address", status=Venue.Status.ACTIVE)
    start = timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=start, ends_at=start + timedelta(hours=1))
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    return actor, coach, member, course, record


def add(actor, record, key="key", order=0):
    return add_training_record_media(
        actor_account_id=actor.id, record_id=record.id, media_type="image",
        storage_key=key, original_filename="photo.jpg", file_size=12, sort_order=order,
    )


def invoke_media_write(operation, actor, record, *, storage=None):
    existing = tuple(record.media_items.order_by("id"))
    if operation == "add":
        return add(actor, record, f"added-{record.id}")
    if operation == "reorder":
        return reorder_training_record_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_ids=[item.id for item in reversed(existing)],
        )
    return request_delete_media(
        actor_account_id=actor.id,
        record_id=record.id,
        media_id=existing[0].id,
        storage=storage or ObservableStorage(),
    )


def test_course_coach_adds_metadata_and_invalid_input_writes_nothing():
    actor, _, _, _, record = context(1)
    item = add(actor, record)
    assert (item.record_id, item.uploaded_by_id, item.storage_key) == (record.id, actor.id, "key")
    with pytest.raises(ValidationError) as caught:
        add_training_record_media(actor_account_id=actor.id, record_id=record.id, media_type="pdf", storage_key="x", original_filename="x", file_size=1)
    assert caught.value.code == "invalid_training_media"
    assert TrainingRecordMedia.objects.count() == 1


def test_upload_preflight_reuses_write_guards_without_persisting_metadata():
    actor, coach, member, course, record = context(2)
    assert validate_training_record_media_upload(
        actor_account_id=actor.id, record_id=record.id
    ) is None
    assert not record.media_items.exists()

    owner = account("13841910001", Role.Code.OWNER)
    with pytest.raises(PermissionDenied) as denied:
        validate_training_record_media_upload(actor_account_id=owner.id, record_id=record.id)
    assert denied.value.code == "permission_denied"

    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status"])
    with pytest.raises(ConflictError) as inactive:
        validate_training_record_media_upload(actor_account_id=actor.id, record_id=record.id)
    assert inactive.value.code == "profile_inactive"
    assert not record.media_items.exists()


@pytest.mark.parametrize("kind", ["owner", "member", "other_coach", "owner_coach"])
def test_only_actual_course_coach_can_write(kind):
    _, _, member, _, record = context(10)
    roles = {"owner": (Role.Code.OWNER,), "member": (Role.Code.MEMBER,), "other_coach": (Role.Code.COACH,), "owner_coach": (Role.Code.OWNER, Role.Code.COACH)}[kind]
    actor = account(f"138419{len(kind):05d}", *roles)
    if Role.Code.COACH in roles: Coach.objects.create(account=actor, name="other")
    if kind == "member": member.account = actor; member.save(update_fields=["account"])
    with pytest.raises(PermissionDenied) as caught: add(actor, record)
    assert caught.value.code == "permission_denied"


def test_disabled_account_profile_and_cancelled_course_have_stable_codes():
    actor, coach, _, course, record = context(20)
    actor.status = UserAccount.Status.DISABLED; actor.save(update_fields=["status"])
    with pytest.raises(PermissionDenied) as error: add(actor, record)
    assert error.value.code == "permission_denied"
    actor.status = UserAccount.Status.ACTIVE; actor.save(update_fields=["status"])
    coach.status = Coach.Status.DISABLED; coach.save(update_fields=["status"])
    with pytest.raises(ConflictError) as error: add(actor, record)
    assert error.value.code == "profile_inactive"
    coach.status = Coach.Status.ACTIVE; coach.save(update_fields=["status"])
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = timezone.now(); course.cancelled_by = account("13841999999", Role.Code.OWNER)
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])
    with pytest.raises(ConflictError) as error: add(actor, record)
    assert error.value.code == "course_cancelled"


def test_complete_reorder_and_all_invalid_shapes_are_atomic():
    actor, _, _, _, record = context(30)
    first, second, third = add(actor, record, "a", 5), add(actor, record, "b", 5), add(actor, record, "c", 9)
    ordered = reorder_training_record_media(actor_account_id=actor.id, record_id=record.id, media_ids=[third.id, first.id, second.id])
    assert [item.id for item in ordered] == [third.id, first.id, second.id]
    assert list(TrainingRecordMedia.objects.order_by("sort_order").values_list("id", flat=True)) == [third.id, first.id, second.id]
    baseline = list(TrainingRecordMedia.objects.order_by("id").values_list("id", "sort_order"))
    other_actor, _, _, _, other_record = context(31); foreign = add(other_actor, other_record, "foreign")
    for bad in ([third.id, first.id], [third.id, third.id, second.id], [third.id, first.id, foreign.id]):
        with pytest.raises(ValidationError) as error:
            reorder_training_record_media(actor_account_id=actor.id, record_id=record.id, media_ids=bad)
        assert error.value.code == "invalid_media_order"
        assert list(TrainingRecordMedia.objects.filter(record=record).order_by("id").values_list("id", "sort_order")) == baseline


def test_delete_fail_closed_preserves_row_and_key_and_never_calls_port():
    actor, _, _, _, record = context(40); item = add(actor, record, "keep/me")
    storage = ObservableStorage()
    with pytest.raises(ConflictError) as error:
        request_delete_media(actor_account_id=actor.id, record_id=record.id, media_id=item.id, storage=storage)
    assert error.value.code == "media_storage_unavailable"
    item.refresh_from_db(); assert item.storage_key == "keep/me"
    assert storage.deleted_keys == []


def test_cross_record_delete_is_scope_hidden_and_port_is_not_called():
    actor, _, _, _, record = context(50)
    other_actor, _, _, _, other_record = context(51); foreign = add(other_actor, other_record)
    storage = ObservableStorage()
    with pytest.raises(NotFoundError):
        request_delete_media(actor_account_id=actor.id, record_id=record.id, media_id=foreign.id, storage=storage)
    assert storage.deleted_keys == []


def test_unexpected_database_error_propagates_and_reorder_rolls_back():
    actor, _, _, _, record = context(60)
    first, second = add(actor, record, "first", 7), add(actor, record, "second", 9)

    class FailSecondMediaUpdate:
        calls = 0

        def __call__(self, execute, sql, params, many, context):
            if sql.lstrip().upper().startswith("UPDATE") and "training_trainingrecordmedia" in sql:
                self.calls += 1
                if self.calls == 2:
                    raise IntegrityError("unexpected media database failure")
            return execute(sql, params, many, context)

    with connection.execute_wrapper(FailSecondMediaUpdate()):
        with pytest.raises(IntegrityError, match="unexpected media database failure"):
            reorder_training_record_media(
                actor_account_id=actor.id,
                record_id=record.id,
                media_ids=[second.id, first.id],
            )

    assert list(
        TrainingRecordMedia.objects.filter(record=record)
        .order_by("id").values_list("sort_order", flat=True)
    ) == [7, 9]


@pytest.mark.parametrize("operation", ["add", "reorder", "delete"])
@pytest.mark.parametrize(
    ("actor_kind", "expected_code"),
    [
        ("owner", "permission_denied"),
        ("member", "permission_denied"),
        ("other_coach", "permission_denied"),
        ("owner_other_coach", "permission_denied"),
        ("disabled_account", "permission_denied"),
        ("disabled_coach", "profile_inactive"),
        ("cancelled", "course_cancelled"),
    ],
)
def test_every_media_write_freezes_actor_profile_and_course_state_matrix(
    operation, actor_kind, expected_code
):
    course_actor, coach, member, course, record = context(70)
    first, second = add(course_actor, record, "first", 4), add(course_actor, record, "second", 8)
    actor = course_actor
    if actor_kind == "owner":
        actor = account("13841700001", Role.Code.OWNER)
    elif actor_kind == "member":
        actor = account("13841700002", Role.Code.MEMBER)
        member.account = actor
        member.save(update_fields=["account"])
    elif actor_kind in {"other_coach", "owner_other_coach"}:
        codes = (Role.Code.COACH,) if actor_kind == "other_coach" else (Role.Code.OWNER, Role.Code.COACH)
        actor = account("13841700003", *codes)
        Coach.objects.create(account=actor, name="other coach")
    elif actor_kind == "disabled_account":
        actor.status = UserAccount.Status.DISABLED
        actor.save(update_fields=["status"])
    elif actor_kind == "disabled_coach":
        coach.status = Coach.Status.DISABLED
        coach.save(update_fields=["status"])
    else:
        course.schedule_status = Course.ScheduleStatus.CANCELLED
        course.cancelled_at = timezone.now()
        course.cancelled_by = account("13841700004", Role.Code.OWNER)
        course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])

    before = list(record.media_items.order_by("id").values_list("id", "storage_key", "sort_order"))
    storage = ObservableStorage()
    error_type = PermissionDenied if expected_code == "permission_denied" else ConflictError
    with pytest.raises(error_type) as caught:
        invoke_media_write(operation, actor, record, storage=storage)
    assert caught.value.code == expected_code
    assert list(record.media_items.order_by("id").values_list("id", "storage_key", "sort_order")) == before
    assert storage.deleted_keys == []
    assert TrainingRecordMedia.objects.filter(id__in=[first.id, second.id]).count() == 2


@pytest.mark.parametrize("operation", ["add", "reorder", "delete"])
@pytest.mark.parametrize("course_phase", ["future", "in_progress", "finished"])
def test_course_coach_media_writes_apply_to_every_non_cancelled_course_phase(
    operation, course_phase
):
    actor, _, _, course, record = context(80)
    now = timezone.now()
    if course_phase == "future":
        course.starts_at, course.ends_at = now + timedelta(hours=1), now + timedelta(hours=2)
    elif course_phase == "in_progress":
        course.starts_at, course.ends_at = now - timedelta(minutes=30), now + timedelta(minutes=30)
    else:
        course.starts_at, course.ends_at = now - timedelta(hours=2), now - timedelta(hours=1)
    course.save(update_fields=["starts_at", "ends_at"])
    first, second = add(actor, record, "first", 4), add(actor, record, "second", 8)
    storage = ObservableStorage()

    if operation == "delete":
        with pytest.raises(ConflictError) as caught:
            invoke_media_write(operation, actor, record, storage=storage)
        assert caught.value.code == "media_storage_unavailable"
        assert record.media_items.filter(id=first.id, storage_key="first").exists()
        assert storage.deleted_keys == []
    else:
        invoke_media_write(operation, actor, record, storage=storage)
        assert record.media_items.filter(id__in=[first.id, second.id]).count() == 2


def test_owner_coach_is_allowed_only_when_they_are_the_real_course_coach():
    actor, _, _, _, record = context(90)
    AccountRole.objects.create(account=actor, role=Role.objects.get(code=Role.Code.OWNER))
    first, second = add(actor, record, "first", 4), add(actor, record, "second", 8)

    added = invoke_media_write("add", actor, record)
    ordered = reorder_training_record_media(
        actor_account_id=actor.id,
        record_id=record.id,
        media_ids=[added.id, second.id, first.id],
    )
    assert [item.id for item in ordered] == [added.id, second.id, first.id]

    storage = ObservableStorage()
    with pytest.raises(ConflictError) as caught:
        request_delete_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_id=first.id,
            storage=storage,
        )
    assert caught.value.code == "media_storage_unavailable"
    assert record.media_items.filter(id=first.id, storage_key="first").exists()
    assert storage.deleted_keys == []


@pytest.mark.parametrize(
    ("operation", "expected_order"),
    [
        ("add", ["account", "course", "coach", "record"]),
        ("reorder", ["account", "course", "coach", "record", "media"]),
        ("delete", ["account", "course", "coach", "record", "media"]),
    ],
)
def test_public_media_commands_use_real_selectors_in_fixed_atomic_lock_order(
    monkeypatch, operation, expected_order
):
    actor, _, _, _, record = context(100)
    first, second = add(actor, record, "first", 4), add(actor, record, "second", 8)
    observed = []

    def wrap(name, real):
        def observed_selector(**kwargs):
            assert connection.in_atomic_block
            result = real(**kwargs)
            assert isinstance(result, tuple)
            detail = tuple(item.id for item in result)
            if name == "media":
                assert detail == tuple(sorted(set(detail)))
            observed.append((name, detail))
            return result
        return observed_selector

    real_selectors = {
        "locked_accounts": training_commands.locked_accounts,
        "locked_courses": training_commands.locked_courses,
        "locked_coaches": training_commands.locked_coaches,
        "locked_training_records": training_commands.locked_training_records,
        "locked_training_record_media": training_commands.locked_training_record_media,
    }
    for attribute, real in real_selectors.items():
        monkeypatch.setattr(
            training_commands,
            attribute,
            wrap(
                {
                    "locked_accounts": "account",
                    "locked_courses": "course",
                    "locked_coaches": "coach",
                    "locked_training_records": "record",
                    "locked_training_record_media": "media",
                }[attribute],
                real,
            ),
        )

    storage = ObservableStorage()
    if operation == "delete":
        with pytest.raises(ConflictError) as caught:
            request_delete_media(
                actor_account_id=actor.id, record_id=record.id,
                media_id=second.id, storage=storage,
            )
        assert caught.value.code == "media_storage_unavailable"
    else:
        invoke_media_write(operation, actor, record, storage=storage)

    assert [name for name, _ in observed] == expected_order
    assert storage.deleted_keys == []


def test_media_locking_selector_deduplicates_sorts_and_evaluates_inside_transaction():
    actor, _, _, _, record = context(110)
    first, second = add(actor, record, "first"), add(actor, record, "second")
    with transaction.atomic():
        locked = locked_training_record_media(media_ids=[second.id, first.id, second.id])
        assert isinstance(locked, tuple)
        assert [item.id for item in locked] == [first.id, second.id]
