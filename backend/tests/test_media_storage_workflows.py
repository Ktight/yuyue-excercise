from dataclasses import replace
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event
from time import monotonic

import pytest
from django.conf import settings
from django.db import DatabaseError, IntegrityError, close_old_connections, connection
from django.test import override_settings
from django.utils import timezone

import application.commands.training as training_commands
import application.commands.accounts as account_commands
import application.media_storage_workflows as media_workflows
from application.commands.accounts import set_account_status
from application.commands.training import (
    delete_training_record_media,
    upload_training_record_media,
)
from application.errors import ApplicationError, ConflictError, ValidationError
from application.media_storage_workflows import retry_due_media_storage_operations
from application.media_storage_workflows import _claim_due_operations, _retry_one
from application.ports import StorageUnavailableError
from apps.accounts.models import Role, UserAccount
from apps.training.models import MediaStorageOperation, TrainingRecordMedia
from tests.test_training_media_commands import account, add, context


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def media_workflow_roles():
    for code in Role.Code.values:
        Role.objects.get_or_create(code=code)


class StorageFake:
    def __init__(self, *, fail_put=False, fail_delete=False):
        self.fail_put = fail_put
        self.fail_delete = fail_delete
        self.puts = []
        self.deletes = []

    def put(self, *, storage_key, stream, size, content_type):
        self.puts.append((storage_key, stream.read(), size, content_type))
        if self.fail_put:
            raise StorageUnavailableError(operation="put")

    def delete(self, *, storage_key):
        self.deletes.append(storage_key)
        if self.fail_delete:
            raise StorageUnavailableError(operation="delete")


@pytest.mark.parametrize(
    ("operation_id", "expected_key"),
    [(1, -1), (2, -2), ((1 << 63) - 1, -((1 << 63) - 1))],
)
def test_advisory_key_is_injective_for_positive_bigauto_ids(
    operation_id, expected_key
):
    assert training_commands._media_operation_advisory_key(operation_id) == expected_key


@pytest.mark.parametrize("operation_id", [True, False, 0, -1, 1 << 63, "1", 1.0])
def test_advisory_key_rejects_noncanonical_or_out_of_bigint_ids(operation_id):
    with pytest.raises(ValueError, match="positive signed-bigint"):
        training_commands._media_operation_advisory_key(operation_id)


def upload(actor, record, storage, **overrides):
    values = {
        "actor_account_id": actor.id,
        "record_id": record.id,
        "stream": BytesIO(b"\xff\xd8\xff\xd9"),
        "file_size": 4,
        "content_type": "image/jpeg",
        "original_filename": "private-name.jpg",
        "storage": storage,
    }
    values.update(overrides)
    return upload_training_record_media(**values)


def test_upload_commits_cleanup_intent_puts_then_finalizes_media():
    actor, _, _, _, record = context(501)
    storage = StorageFake()

    media = upload(actor, record, storage)

    assert media.storage_key.startswith(f"training-records/{record.id}/")
    assert len(media.storage_key.rsplit("/", 1)[1]) == 32
    assert "private-name" not in media.storage_key
    assert storage.puts == [(media.storage_key, b"\xff\xd8\xff\xd9", 4, "image/jpeg")]
    assert media.media_type == TrainingRecordMedia.MediaType.IMAGE
    assert not MediaStorageOperation.objects.exists()


def test_put_failure_keeps_pending_cleanup_intent_with_stable_error():
    actor, _, _, _, record = context(502)
    storage = StorageFake(fail_put=True)

    with pytest.raises(ConflictError) as caught:
        upload(actor, record, storage)

    assert caught.value.code == "media_storage_unavailable"
    operation = MediaStorageOperation.objects.get()
    assert (
        operation.operation_type,
        operation.state,
        operation.record_id,
        operation.attempts,
        operation.last_error,
    ) == ("upload_cleanup", "pending", record.id, 1, "media_storage_unavailable")
    assert operation.next_attempt_at is not None
    assert not record.media_items.exists()


def test_database_finalize_failure_keeps_processing_cleanup_intent(monkeypatch):
    actor, _, _, _, record = context(503)
    storage = StorageFake()

    def fail_finalize(**kwargs):
        raise DatabaseError("database unavailable")

    monkeypatch.setattr(training_commands, "_finalize_media_upload", fail_finalize)
    with pytest.raises(ConflictError) as caught:
        upload(actor, record, storage)

    assert caught.value.code == "media_persistence_unavailable"
    operation = MediaStorageOperation.objects.get()
    assert operation.state == "processing"
    assert operation.storage_key == storage.puts[0][0]
    assert not record.media_items.exists()


def test_upload_rejects_size_mime_and_count_before_storage_or_intent():
    actor, _, _, _, record = context(504)
    storage = StorageFake()
    tiny = replace(settings.MEDIA_STORAGE, max_file_bytes=4, max_items_per_record=1)
    with override_settings(MEDIA_STORAGE=tiny):
        with pytest.raises(ValidationError) as too_large:
            upload(actor, record, storage, file_size=5)
        assert too_large.value.code == "media_file_too_large"
        with pytest.raises(ValidationError) as bad_mime:
            upload(actor, record, storage, file_size=4, content_type="text/plain")
        assert bad_mime.value.code == "invalid_media_file"
        with pytest.raises(ValidationError) as forged_mime:
            upload(
                actor, record, storage, file_size=4,
                content_type="image/png", stream=BytesIO(b"\xff\xd8\xff\xd9"),
            )
        assert forged_mime.value.code == "invalid_media_file"
        add(actor, record, "existing")
        with pytest.raises(ConflictError) as limit:
            upload(actor, record, storage, file_size=1)
        assert limit.value.code == "media_limit_reached"
    assert storage.puts == []
    assert not MediaStorageOperation.objects.exists()


def test_delete_marks_hidden_calls_storage_and_finalizes_rows():
    actor, _, _, _, record = context(505)
    media = add(actor, record, "delete-key")
    storage = StorageFake()

    delete_training_record_media(
        actor_account_id=actor.id,
        record_id=record.id,
        media_id=media.id,
        storage=storage,
    )

    assert storage.deletes == ["delete-key"]
    assert not TrainingRecordMedia.objects.filter(id=media.id).exists()
    assert not MediaStorageOperation.objects.exists()


def test_delete_failure_preserves_hidden_media_and_pending_operation():
    actor, _, _, _, record = context(506)
    media = add(actor, record, "retry-delete")
    original_order = media.sort_order
    storage = StorageFake(fail_delete=True)

    with pytest.raises(ConflictError) as caught:
        delete_training_record_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_id=media.id,
            storage=storage,
        )

    assert caught.value.code == "media_storage_unavailable"
    media.refresh_from_db()
    assert (media.storage_state, media.storage_key, media.sort_order) == (
        "pending_delete", "retry-delete", original_order
    )
    operation = MediaStorageOperation.objects.get(media=media)
    assert (operation.state, operation.attempts, operation.last_error) == (
        "pending", 1, "media_storage_unavailable"
    )


def test_delete_database_finalize_failure_keeps_replayable_facts(monkeypatch):
    actor, _, _, _, record = context(5061)
    media = add(actor, record, "deleted-object-key")
    storage = StorageFake()

    def fail_finalize(**kwargs):
        raise DatabaseError("database unavailable")

    monkeypatch.setattr(training_commands, "_finalize_media_delete", fail_finalize)
    with pytest.raises(ConflictError) as caught:
        delete_training_record_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_id=media.id,
            storage=storage,
        )

    assert caught.value.code == "media_persistence_unavailable"
    media.refresh_from_db()
    operation = MediaStorageOperation.objects.get(media=media)
    assert (media.storage_state, operation.state, operation.storage_key) == (
        "pending_delete", "processing", media.storage_key
    )
    assert storage.deletes == [media.storage_key]


def test_retry_delete_is_idempotent_and_finalizes_pending_rows():
    actor, _, _, _, record = context(5062)
    media = add(actor, record, "retry-finalize")
    media.storage_state = "pending_delete"
    media.save(update_fields=["storage_state"])
    operation = MediaStorageOperation.objects.create(
        operation_type="delete", state="pending", record=record, media=media,
        storage_key=media.storage_key,
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    storage = StorageFake()

    results = retry_due_media_storage_operations(storage=storage)

    assert [(item.operation_id, item.status) for item in results] == [
        (operation.id, "completed")
    ]
    assert storage.deletes == ["retry-finalize"]
    assert not TrainingRecordMedia.objects.filter(id=media.id).exists()
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()


def test_retry_cleanup_never_deletes_a_key_referenced_by_valid_media():
    actor, _, _, _, record = context(507)
    media = add(actor, record, "shared-key")
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup",
        state="pending",
        record=record,
        storage_key=media.storage_key,
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    storage = StorageFake()

    results = retry_due_media_storage_operations(storage=storage)

    assert results[0].status == "completed"
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()
    assert TrainingRecordMedia.objects.filter(id=media.id).exists()
    assert storage.deletes == []


@pytest.mark.parametrize("storage_state", ["ready", "pending_delete"])
def test_cleanup_checks_valid_key_references_across_all_records(storage_state):
    _, _, _, _, cleanup_record = context(5072)
    other_actor, _, _, _, other_record = context(5073)
    referenced = add(other_actor, other_record, "global-shared-key")
    referenced.storage_state = storage_state
    referenced.save(update_fields=["storage_state"])
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=cleanup_record,
        storage_key=referenced.storage_key,
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    storage = StorageFake()

    results = retry_due_media_storage_operations(storage=storage)

    assert [(item.operation_id, item.status) for item in results] == [
        (operation.id, "completed")
    ]
    assert storage.deletes == []
    assert TrainingRecordMedia.objects.filter(id=referenced.id).exists()
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()


def test_legacy_metadata_write_cannot_claim_an_active_cleanup_key():
    actor, _, _, _, record = context(5071)
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup",
        state="processing",
        record=record,
        storage_key="reserved-key",
        next_attempt_at=timezone.now() + timedelta(minutes=1),
    )

    with pytest.raises(ConflictError) as caught:
        add(actor, record, operation.storage_key)

    assert caught.value.code == "media_operation_in_progress"
    assert not record.media_items.exists()


def test_retry_delete_revalidates_cross_table_facts_before_storage():
    actor, _, _, _, record = context(508)
    media = add(actor, record, "media-key")
    operation = MediaStorageOperation.objects.create(
        operation_type="delete",
        state="pending",
        record=record,
        media=media,
        storage_key="wrong-key",
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    storage = StorageFake()

    results = retry_due_media_storage_operations(storage=storage)

    assert (results[0].status, results[0].error_code) == (
        "failed", "media_operation_invalid"
    )
    operation.refresh_from_db()
    assert operation.state == "pending"
    assert storage.deletes == []


def test_reorder_rejects_pending_delete_and_preserves_all_orders():
    actor, _, _, _, record = context(5081)
    first = add(actor, record, "ready", 7)
    second = add(actor, record, "pending", 9)
    second.storage_state = "pending_delete"
    second.save(update_fields=["storage_state"])

    with pytest.raises(ConflictError) as caught:
        training_commands.reorder_training_record_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_ids=[second.id, first.id],
        )

    assert caught.value.code == "media_operation_in_progress"
    assert list(
        record.media_items.order_by("id").values_list(
            "id", "storage_key", "sort_order", "storage_state"
        )
    ) == [
        (first.id, "ready", 7, "ready"),
        (second.id, "pending", 9, "pending_delete"),
    ]


def test_unknown_delete_operation_integrity_error_propagates_and_rolls_back(monkeypatch):
    actor, _, _, _, record = context(5082)
    media = add(actor, record, "unknown-integrity", 4)

    def fail_create(**kwargs):
        raise IntegrityError("unknown operation constraint")

    monkeypatch.setattr(MediaStorageOperation.objects, "create", fail_create)
    with pytest.raises(IntegrityError, match="unknown operation constraint"):
        delete_training_record_media(
            actor_account_id=actor.id,
            record_id=record.id,
            media_id=media.id,
            storage=StorageFake(),
        )

    media.refresh_from_db()
    assert (media.storage_state, media.storage_key, media.sort_order) == (
        "ready", "unknown-integrity", 4
    )
    assert not MediaStorageOperation.objects.exists()


def test_stale_worker_claim_is_rejected_before_storage_side_effect():
    _, _, _, _, record = context(5083)
    now = timezone.now()
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="stale-worker", next_attempt_at=now - timedelta(seconds=1),
    )
    claim = _claim_due_operations(batch_size=1, clock=lambda: now)[0]
    newer_lease = now + timedelta(minutes=2)
    MediaStorageOperation.objects.filter(id=operation.id).update(
        state="processing", next_attempt_at=newer_lease
    )
    storage = StorageFake()

    result = _retry_one(claim=claim, storage=storage, clock=lambda: now)

    assert (result.status, result.error_code) == ("skipped", "media_lease_lost")
    operation.refresh_from_db()
    assert operation.next_attempt_at == newer_lease
    assert storage.deletes == []


def test_retry_batch_continues_after_storage_failure_and_honors_unexpired_lease():
    actor, _, _, _, record = context(509)
    now = timezone.now()
    first = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="first", next_attempt_at=now - timedelta(seconds=1),
    )
    second = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="second", next_attempt_at=now - timedelta(seconds=1),
    )
    leased = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="processing", record=record,
        storage_key="leased", next_attempt_at=now + timedelta(minutes=1),
    )

    class FailFirst(StorageFake):
        def delete(self, *, storage_key):
            self.deletes.append(storage_key)
            if storage_key == "first":
                raise StorageUnavailableError(operation="delete")

    storage = FailFirst()
    results = retry_due_media_storage_operations(storage=storage, clock=lambda: now)

    assert [(item.operation_id, item.status) for item in results] == [
        (first.id, "failed"), (second.id, "completed")
    ]
    first.refresh_from_db()
    assert (first.state, first.attempts) == ("pending", 1)
    assert not MediaStorageOperation.objects.filter(id=second.id).exists()
    leased.refresh_from_db()
    assert leased.state == "processing"


def _independent(operation):
    close_old_connections()
    try:
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SET lock_timeout = '5s'")
                cursor.execute("SET statement_timeout = '8s'")
        return operation()
    except ApplicationError as error:
        return error.code
    finally:
        close_old_connections()


@pytest.mark.django_db(transaction=True)
def test_postgres_concurrent_uploads_cannot_cross_media_limit():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL concurrency proof")
    actor, _, _, _, record = context(510)
    put_entered = Event()
    release_put = Event()

    class BlockingPut(StorageFake):
        def put(self, **kwargs):
            super().put(**kwargs)
            put_entered.set()
            if not release_put.wait(5):
                raise AssertionError("upload coordinator did not release put")

    first_storage = BlockingPut()
    second_storage = StorageFake()
    limited = replace(settings.MEDIA_STORAGE, max_items_per_record=1)
    with override_settings(MEDIA_STORAGE=limited):
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(
                _independent,
                lambda: upload(actor, record, first_storage),
            )
            assert put_entered.wait(5)
            second = pool.submit(
                _independent,
                lambda: upload(actor, record, second_storage),
            )
            assert second.result(timeout=8) == "media_limit_reached"
            release_put.set()
            created = first.result(timeout=8)

    assert isinstance(created, TrainingRecordMedia)
    assert record.media_items.count() == 1
    assert len(first_storage.puts) == 1
    assert second_storage.puts == []
    assert not MediaStorageOperation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_concurrent_delete_calls_storage_once():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL concurrency proof")
    actor, _, _, _, record = context(511)
    media = add(actor, record, "one-delete")
    delete_entered = Event()
    release_delete = Event()

    class BlockingDelete(StorageFake):
        def delete(self, *, storage_key):
            self.deletes.append(storage_key)
            delete_entered.set()
            if not release_delete.wait(5):
                raise AssertionError("delete coordinator did not release storage")

    first_storage = BlockingDelete()
    second_storage = StorageFake()
    invoke = lambda storage: delete_training_record_media(
        actor_account_id=actor.id,
        record_id=record.id,
        media_id=media.id,
        storage=storage,
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_independent, lambda: invoke(first_storage))
        assert delete_entered.wait(5)
        second = pool.submit(_independent, lambda: invoke(second_storage))
        assert second.result(timeout=8) == "media_operation_in_progress"
        release_delete.set()
        assert first.result(timeout=8) is None

    assert first_storage.deletes == ["one-delete"]
    assert second_storage.deletes == []
    assert not TrainingRecordMedia.objects.filter(id=media.id).exists()
    assert not MediaStorageOperation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_retry_workers_skip_locked_without_duplicate_storage_call(monkeypatch):
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL skip_locked proof")
    _, _, _, _, record = context(512)
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup",
        state="pending",
        record=record,
        storage_key="worker-once",
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    first_locked = Event()
    release_first = Event()
    real_selector = media_workflows.due_media_storage_operations

    def coordinated_selector(**kwargs):
        selected = real_selector(**kwargs)
        if selected:
            first_locked.set()
            if not release_first.wait(5):
                raise AssertionError("worker coordinator did not release lock")
        return selected

    monkeypatch.setattr(
        media_workflows, "due_media_storage_operations", coordinated_selector
    )
    first_storage = StorageFake()
    second_storage = StorageFake()
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(storage=first_storage),
        )
        assert first_locked.wait(5)
        second = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(storage=second_storage),
        )
        assert second.result(timeout=8) == ()
        release_first.set()
        first_result = first.result(timeout=8)

    assert [(item.operation_id, item.status) for item in first_result] == [
        (operation.id, "completed")
    ]
    assert first_storage.deletes == ["worker-once"]
    assert second_storage.deletes == []
    assert not MediaStorageOperation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_upload_finalize_rechecks_account_after_waiting_for_disable(monkeypatch):
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL lock-after-wait proof")
    actor, _, _, _, record = context(513)
    owner = account("13841513001", Role.Code.OWNER)
    put_entered = Event()
    release_put = Event()
    disable_locked = Event()
    release_disable = Event()
    pids = {}

    class CoordinatedPut(StorageFake):
        def put(self, **kwargs):
            super().put(**kwargs)
            put_entered.set()
            if not release_put.wait(5):
                raise AssertionError("upload coordinator did not release put")

    real_locked_accounts = account_commands.locked_accounts

    def hold_disabled_account_lock(**kwargs):
        rows = real_locked_accounts(**kwargs)
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pids["disable"] = cursor.fetchone()[0]
        disable_locked.set()
        if not release_disable.wait(5):
            raise AssertionError("disable coordinator did not release account lock")
        return rows

    monkeypatch.setattr(
        account_commands, "locked_accounts", hold_disabled_account_lock
    )
    storage = CoordinatedPut()

    def run_upload():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pids["upload"] = cursor.fetchone()[0]
        return upload(actor, record, storage)

    with ThreadPoolExecutor(max_workers=2) as pool:
        uploading = pool.submit(_independent, run_upload)
        assert put_entered.wait(5)
        disabling = pool.submit(
            _independent,
            lambda: set_account_status(
                actor_account_id=owner.id,
                account_id=actor.id,
                status=UserAccount.Status.DISABLED,
            ),
        )
        assert disable_locked.wait(5)
        release_put.set()
        deadline = monotonic() + 5
        blocked = False
        while monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_blocking_pids(%s)", [pids["upload"]])
                if pids["disable"] in cursor.fetchone()[0]:
                    blocked = True
                    break
        assert blocked, "upload finalize never waited for the account disable lock"
        release_disable.set()
        assert getattr(disabling.result(timeout=8), "id", None) == actor.id
        assert uploading.result(timeout=8) == "permission_denied"

    actor.refresh_from_db()
    assert actor.status == UserAccount.Status.DISABLED
    assert not record.media_items.exists()
    operation = MediaStorageOperation.objects.get()
    assert operation.operation_type == "upload_cleanup"
    assert operation.storage_key == storage.puts[0][0]


@pytest.mark.django_db(transaction=True)
def test_postgres_reclaimed_worker_fences_stale_worker_before_storage():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL lease fencing proof")
    _, _, _, _, record = context(514)
    started_at = timezone.now()
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="lease-fenced", next_attempt_at=started_at - timedelta(seconds=1),
    )
    first_claimed = Event()
    release_first = Event()
    first_storage = StorageFake()
    second_storage = StorageFake()

    def stale_worker():
        claim = _claim_due_operations(batch_size=1, clock=lambda: started_at)[0]
        first_claimed.set()
        if not release_first.wait(5):
            raise AssertionError("worker coordinator did not release stale claim")
        return _retry_one(claim=claim, storage=first_storage, clock=lambda: started_at)

    def reclaiming_worker():
        assert first_claimed.wait(5)
        reclaimed_at = started_at + timedelta(minutes=2)
        claim = _claim_due_operations(batch_size=1, clock=lambda: reclaimed_at)[0]
        result = _retry_one(
            claim=claim, storage=second_storage, clock=lambda: reclaimed_at
        )
        release_first.set()
        return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        stale = pool.submit(_independent, stale_worker)
        winner = pool.submit(_independent, reclaiming_worker)
        winner_result = winner.result(timeout=8)
        stale_result = stale.result(timeout=8)

    assert (winner_result.operation_id, winner_result.status) == (
        operation.id, "completed"
    )
    assert (stale_result.status, stale_result.error_code) == (
        "skipped", "media_lease_lost"
    )
    assert first_storage.deletes == []
    assert second_storage.deletes == ["lease-fenced"]
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_delete_first_makes_concurrent_reorder_fail_stably():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL delete/reorder proof")
    actor, _, _, _, record = context(515)
    first = add(actor, record, "delete-first", 7)
    second = add(actor, record, "keep-second", 9)
    delete_entered = Event()
    release_delete = Event()

    class BlockingDelete(StorageFake):
        def delete(self, *, storage_key):
            self.deletes.append(storage_key)
            delete_entered.set()
            if not release_delete.wait(5):
                raise AssertionError("coordinator did not release delete")

    storage = BlockingDelete()
    with ThreadPoolExecutor(max_workers=2) as pool:
        deleting = pool.submit(
            _independent,
            lambda: delete_training_record_media(
                actor_account_id=actor.id, record_id=record.id,
                media_id=first.id, storage=storage,
            ),
        )
        assert delete_entered.wait(5)
        reordering = pool.submit(
            _independent,
            lambda: training_commands.reorder_training_record_media(
                actor_account_id=actor.id, record_id=record.id,
                media_ids=[second.id, first.id],
            ),
        )
        assert reordering.result(timeout=8) == "media_operation_in_progress"
        release_delete.set()
        assert deleting.result(timeout=8) is None

    assert storage.deletes == ["delete-first"]
    assert list(record.media_items.values_list("id", "storage_key", "sort_order")) == [
        (second.id, "keep-second", 9)
    ]
    assert not MediaStorageOperation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_reorder_first_commits_before_waiting_delete(monkeypatch):
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL reorder/delete proof")
    actor, _, _, _, record = context(516)
    first = add(actor, record, "delete-after", 7)
    second = add(actor, record, "ordered-first", 9)
    reorder_locked = Event()
    release_reorder = Event()
    pids = {}
    held = {"done": False}
    real_media_lock = training_commands.locked_training_record_media

    def hold_first_media_lock(**kwargs):
        rows = real_media_lock(**kwargs)
        if not held["done"]:
            held["done"] = True
            reorder_locked.set()
            if not release_reorder.wait(5):
                raise AssertionError("coordinator did not release reorder")
        return rows

    monkeypatch.setattr(
        training_commands, "locked_training_record_media", hold_first_media_lock
    )
    storage = StorageFake()

    def run_reorder():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pids["reorder"] = cursor.fetchone()[0]
        result = training_commands.reorder_training_record_media(
            actor_account_id=actor.id, record_id=record.id,
            media_ids=[second.id, first.id],
        )
        return tuple(item.id for item in result)

    def run_delete():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            pids["delete"] = cursor.fetchone()[0]
        return delete_training_record_media(
            actor_account_id=actor.id, record_id=record.id,
            media_id=first.id, storage=storage,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        reordering = pool.submit(_independent, run_reorder)
        assert reorder_locked.wait(5)
        deleting = pool.submit(_independent, run_delete)
        deadline = monotonic() + 5
        blocked = False
        while monotonic() < deadline:
            if "delete" not in pids:
                continue
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_blocking_pids(%s)", [pids["delete"]])
                if pids["reorder"] in cursor.fetchone()[0]:
                    blocked = True
                    break
        assert blocked, "delete never waited for the reorder transaction"
        release_reorder.set()
        assert reordering.result(timeout=8) == (second.id, first.id)
        assert deleting.result(timeout=8) is None

    assert storage.deletes == ["delete-after"]
    assert list(record.media_items.values_list("id", "storage_key", "sort_order")) == [
        (second.id, "ordered-first", 0)
    ]
    assert not MediaStorageOperation.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_inflight_upload_blocks_expired_cleanup_reclaim():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL advisory single-flight proof")
    actor, _, _, _, record = context(517)
    started_at = timezone.now()
    put_entered = Event()
    release_put = Event()

    class BlockingPut(StorageFake):
        def put(self, **kwargs):
            super().put(**kwargs)
            put_entered.set()
            if not release_put.wait(5):
                raise AssertionError("coordinator did not release upload")

    original_storage = BlockingPut()
    worker_storage = StorageFake()
    with ThreadPoolExecutor(max_workers=2) as pool:
        original = pool.submit(
            _independent,
            lambda: upload(
                actor, record, original_storage, clock=lambda: started_at
            ),
        )
        assert put_entered.wait(5)
        operation = MediaStorageOperation.objects.get()
        original_lease = operation.next_attempt_at
        worker = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(
                storage=worker_storage,
                clock=lambda: started_at + timedelta(minutes=2),
            ),
        )
        worker_result = worker.result(timeout=8)
        operation.refresh_from_db()
        assert operation.next_attempt_at == original_lease
        assert [(item.status, item.error_code) for item in worker_result] == [
            ("skipped", "media_operation_in_flight")
        ]
        assert worker_storage.deletes == []
        release_put.set()
        media = original.result(timeout=8)

    assert isinstance(media, TrainingRecordMedia)
    assert original_storage.puts[0][0] == media.storage_key
    assert not MediaStorageOperation.objects.exists()
    assert record.media_items.filter(id=media.id, storage_state="ready").exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_inflight_worker_blocks_expired_worker_reclaim():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL advisory single-flight proof")
    _, _, _, _, record = context(518)
    started_at = timezone.now()
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="worker-inflight", next_attempt_at=started_at - timedelta(seconds=1),
    )
    delete_entered = Event()
    release_delete = Event()

    class BlockingDelete(StorageFake):
        def delete(self, *, storage_key):
            self.deletes.append(storage_key)
            delete_entered.set()
            if not release_delete.wait(5):
                raise AssertionError("coordinator did not release worker")

    first_storage = BlockingDelete()
    second_storage = StorageFake()
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(
                storage=first_storage, clock=lambda: started_at
            ),
        )
        assert delete_entered.wait(5)
        operation.refresh_from_db()
        first_lease = operation.next_attempt_at
        second = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(
                storage=second_storage,
                clock=lambda: started_at + timedelta(minutes=2),
            ),
        )
        second_result = second.result(timeout=8)
        operation.refresh_from_db()
        assert operation.next_attempt_at == first_lease
        assert [(item.status, item.error_code) for item in second_result] == [
            ("skipped", "media_operation_in_flight")
        ]
        assert second_storage.deletes == []
        release_delete.set()
        first_result = first.result(timeout=8)

    assert [(item.operation_id, item.status) for item in first_result] == [
        (operation.id, "completed")
    ]
    assert first_storage.deletes == ["worker-inflight"]
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_advisory_barrier_releases_when_holder_connection_closes():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL advisory crash-release proof")
    _, _, _, _, record = context(519)
    now = timezone.now()
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="released-after-close",
        next_attempt_at=now - timedelta(seconds=1),
    )
    barrier_held = Event()

    def crashed_holder():
        close_old_connections()
        try:
            with training_commands._media_operation_barrier(
                operation.id, wait=True
            ) as acquired:
                assert acquired
                barrier_held.set()
                connection.close()
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        crashed = pool.submit(crashed_holder)
        assert barrier_held.wait(5)
        crashed.result(timeout=8)
        storage = StorageFake()
        recovered = pool.submit(
            _independent,
            lambda: retry_due_media_storage_operations(
                storage=storage, clock=lambda: now
            ),
        ).result(timeout=8)

    assert [(item.operation_id, item.status) for item in recovered] == [
        (operation.id, "completed")
    ]
    assert storage.deletes == ["released-after-close"]
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()


@pytest.mark.django_db(transaction=True)
def test_postgres_advisory_keys_are_distinct_and_same_key_releases_correctly():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL advisory key proof")
    _, _, _, _, first_record = context(521)
    _, _, _, _, second_record = context(522)
    first = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=first_record,
        storage_key="first-advisory", next_attempt_at=timezone.now(),
    )
    second = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=second_record,
        storage_key="second-advisory", next_attempt_at=timezone.now(),
    )
    held = Event()
    release = Event()

    def hold_first():
        with training_commands._media_operation_barrier(
            first.id, wait=True
        ) as acquired:
            assert acquired
            held.set()
            if not release.wait(5):
                raise AssertionError("coordinator did not release advisory lock")

    def try_key(operation_id):
        with training_commands._media_operation_barrier(
            operation_id, wait=False
        ) as acquired:
            return acquired

    with ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(_independent, hold_first)
        assert held.wait(5)
        distinct_and_same = pool.submit(
            _independent,
            lambda: (try_key(second.id), try_key(first.id)),
        ).result(timeout=8)
        assert distinct_and_same == (True, False)
        release.set()
        assert holder.result(timeout=8) is None
        reacquired = pool.submit(
            _independent, lambda: try_key(first.id)
        ).result(timeout=8)

    assert reacquired is True
    assert training_commands._media_operation_advisory_key(first.id) != (
        training_commands._media_operation_advisory_key(second.id)
    )
