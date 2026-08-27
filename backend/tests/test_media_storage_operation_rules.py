from datetime import datetime, timedelta, timezone

import pytest

from apps.training.rules import media_storage_operation_is_due


NOW = datetime(2026, 8, 11, 8, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("state", "next_attempt_at", "expected"),
    [
        ("pending", None, True),
        ("pending", NOW, True),
        ("pending", NOW - timedelta(microseconds=1), True),
        ("pending", NOW + timedelta(microseconds=1), False),
        ("processing", None, False),
        ("processing", NOW, True),
        ("processing", NOW - timedelta(microseconds=1), True),
        ("processing", NOW + timedelta(microseconds=1), False),
        ("done", NOW - timedelta(seconds=1), False),
    ],
)
def test_pending_and_expired_processing_are_the_only_due_states(
    state, next_attempt_at, expected
):
    assert media_storage_operation_is_due(
        state=state, next_attempt_at=next_attempt_at, now=NOW
    ) is expected


@pytest.mark.parametrize("field", ["now", "next_attempt_at"])
def test_due_rule_rejects_naive_time(field):
    values = {"state": "processing", "next_attempt_at": NOW, "now": NOW}
    values[field] = values[field].replace(tzinfo=None)
    assert media_storage_operation_is_due(**values) is False
