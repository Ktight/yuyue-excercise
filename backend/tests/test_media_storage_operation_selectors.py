from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
import re
import socket
from threading import Event

import pytest
from django.db import close_old_connections, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.training.models import MediaStorageOperation
from apps.training.selectors import (
    due_media_storage_operations,
    locked_media_storage_operations,
    media_for_record_scope,
    media_item_for_record_scope,
)
from tests.test_media_storage_operation_models import context


pytestmark = pytest.mark.django_db


def make_operation(suffix, *, state="pending", next_attempt_at=None):
    record, _ = context(suffix)
    return MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state=state, record=record,
        storage_key=f"operations/{suffix}", next_attempt_at=next_attempt_at,
    )


def assert_operation_order_by(sql, expected_columns):
    match = re.search(
        r"\bORDER BY\b(?P<ordering>.*?)(?:\bLIMIT\b|\bFOR UPDATE\b|$)",
        sql,
        flags=re.IGNORECASE | re.DOTALL,
    )
    assert match is not None, sql
    ordered_columns = re.findall(
        r'\."([^"]+)"\s+ASC(?:\s+NULLS\s+FIRST)?',
        match.group("ordering"),
        flags=re.IGNORECASE,
    )
    assert ordered_columns == expected_columns, sql


def operation_select_sql(captured_queries):
    matching = [
        query["sql"]
        for query in captured_queries
        if "training_mediastorageoperation" in query["sql"]
        and "ORDER BY" in query["sql"].upper()
    ]
    assert len(matching) == 1, matching
    return matching[0]


def test_lock_selector_deduplicates_ids_orders_ascending_and_materializes():
    first = make_operation("lock-first")
    second = make_operation("lock-second")
    with CaptureQueriesContext(connection) as captured:
        with transaction.atomic():
            selected = locked_media_storage_operations(
                operation_ids=[second.id, first.id, second.id]
            )
    assert isinstance(selected, tuple)
    assert [item.id for item in selected] == [first.id, second.id]
    assert_operation_order_by(operation_select_sql(captured), ["id"])


def test_due_selector_uses_retry_time_created_time_and_id_and_materializes():
    now = timezone.now()
    earliest_retry_but_newest = make_operation(
        "due-next-first", state="processing", next_attempt_at=now - timedelta(minutes=3)
    )
    same_retry_newer = make_operation(
        "due-created-later", state="processing", next_attempt_at=now - timedelta(minutes=2)
    )
    same_retry_older = make_operation(
        "due-created-earlier", state="processing", next_attempt_at=now - timedelta(minutes=2)
    )
    same_time_lower_id = make_operation(
        "due-id-first", state="processing", next_attempt_at=now - timedelta(minutes=1)
    )
    same_time_higher_id = make_operation(
        "due-id-second", state="processing", next_attempt_at=now - timedelta(minutes=1)
    )
    shared_created_at = now - timedelta(hours=1)
    MediaStorageOperation.objects.filter(id=earliest_retry_but_newest.id).update(
        created_at=now
    )
    MediaStorageOperation.objects.filter(id=same_retry_newer.id).update(
        created_at=now - timedelta(minutes=5)
    )
    MediaStorageOperation.objects.filter(id=same_retry_older.id).update(
        created_at=now - timedelta(minutes=10)
    )
    MediaStorageOperation.objects.filter(
        id__in=[same_time_lower_id.id, same_time_higher_id.id]
    ).update(created_at=shared_created_at)
    make_operation("future-pending", next_attempt_at=now + timedelta(minutes=1))
    make_operation("leased", state="processing", next_attempt_at=now + timedelta(minutes=1))

    with CaptureQueriesContext(connection) as captured:
        with transaction.atomic():
            selected = due_media_storage_operations(now=now, limit=5)
    assert isinstance(selected, tuple)
    assert [item.id for item in selected] == [
        earliest_retry_but_newest.id,
        same_retry_older.id,
        same_retry_newer.id,
        same_time_lower_id.id,
        same_time_higher_id.id,
    ]
    assert_operation_order_by(
        operation_select_sql(captured), ["next_attempt_at", "created_at", "id"]
    )


def test_sqlite_path_materializes_without_claiming_skip_locked_proof():
    if connection.vendor != "sqlite":
        pytest.skip("SQLite compatibility assertion")
    item = make_operation("sqlite")
    with transaction.atomic():
        selected = due_media_storage_operations(now=timezone.now(), limit=1)
    assert selected == (item,)


def test_pending_delete_media_is_hidden_from_public_scope_selectors():
    record, media = context("hidden-pending-delete")
    media.storage_state = "pending_delete"
    media.save(update_fields=["storage_state"])
    values = {
        "role_codes": {"owner"}, "account_is_active": True,
        "coach_id": None, "member_id": None, "coach_is_active": False,
        "member_is_active": False, "now": timezone.now(),
    }
    assert not media_for_record_scope(record_id=record.id, **values).exists()
    assert media_item_for_record_scope(
        record_id=record.id, media_id=media.id, **values
    ) is None


def test_persistence_and_due_selection_make_no_network_storage_call(monkeypatch):
    item = make_operation("network-sentinel")

    def fail_network(*args, **kwargs):
        raise AssertionError("persistence task must not call object storage")

    monkeypatch.setattr(socket.socket, "connect", fail_network)
    with transaction.atomic():
        selected = due_media_storage_operations(now=timezone.now(), limit=1)
    assert selected == (item,)


@pytest.mark.django_db(transaction=True)
def test_postgres_due_workers_skip_locked_operation_without_duplicate_claim():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL skip_locked proof")
    retry_at = timezone.now() - timedelta(minutes=1)
    later_created_lower_id = make_operation(
        "pg-created-later", state="processing", next_attempt_at=retry_at
    )
    earlier_created = make_operation(
        "pg-created-earlier", state="processing", next_attempt_at=retry_at
    )
    later_created_higher_id = make_operation(
        "pg-id-second", state="processing", next_attempt_at=retry_at
    )
    shared_created_at = timezone.now() - timedelta(minutes=5)
    MediaStorageOperation.objects.filter(id=earlier_created.id).update(
        created_at=shared_created_at - timedelta(minutes=1)
    )
    MediaStorageOperation.objects.filter(
        id__in=[later_created_lower_id.id, later_created_higher_id.id]
    ).update(created_at=shared_created_at)
    first_locked = Event()
    release_first = Event()

    def hold_first():
        close_old_connections()
        try:
            with CaptureQueriesContext(connection) as captured:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout = '2s'")
                        cursor.execute("SET LOCAL statement_timeout = '5s'")
                    selected = due_media_storage_operations(now=timezone.now(), limit=1)
                    first_locked.set()
                    if not release_first.wait(5):
                        raise AssertionError("coordinator did not release first worker")
                    return (
                        tuple(item.id for item in selected),
                        operation_select_sql(captured),
                    )
        finally:
            close_old_connections()

    def claim_remaining():
        if not first_locked.wait(5):
            raise AssertionError("first worker did not acquire its row")
        close_old_connections()
        try:
            with CaptureQueriesContext(connection) as captured:
                with transaction.atomic():
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout = '2s'")
                        cursor.execute("SET LOCAL statement_timeout = '5s'")
                    selected = tuple(
                        item.id for item in due_media_storage_operations(
                            now=timezone.now(), limit=2
                        )
                    )
                    return selected, operation_select_sql(captured)
        finally:
            release_first.set()
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        held = pool.submit(hold_first)
        remaining = pool.submit(claim_remaining)
        held_ids, held_sql = held.result(timeout=8)
        remaining_ids, remaining_sql = remaining.result(timeout=8)
        assert held_ids == (earlier_created.id,)
        assert remaining_ids == (
            later_created_lower_id.id,
            later_created_higher_id.id,
        )
        for sql in (held_sql, remaining_sql):
            assert "FOR UPDATE SKIP LOCKED" in sql.upper()
            assert_operation_order_by(
                sql, ["next_attempt_at", "created_at", "id"]
            )
