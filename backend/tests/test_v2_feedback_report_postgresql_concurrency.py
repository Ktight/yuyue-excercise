"""PostgreSQL-only proof for feedback uniqueness and report version allocation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from application.commands.v2_feedback_reports import create_stage_report, create_student_feedback
from application.errors import ConflictError
from apps.feedback.models import StageReport, StudentFeedback
from tests.test_v2_feedback_report_api import _result_fixture


pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="需要 PostgreSQL 行锁语义"),
]


def _run_concurrently(functions):
    barrier = Barrier(len(functions))

    def execute(function):
        close_old_connections()
        barrier.wait(timeout=10)
        try:
            return ("ok", function())
        except ConflictError as exc:
            return (exc.code, None)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=len(functions)) as pool:
        return list(pool.map(execute, functions))


def test_concurrent_feedback_creation_keeps_exactly_one_feedback():
    _, _, _, _, student_account, _, record, _, _ = _result_fixture()
    results = _run_concurrently([
        lambda: create_student_feedback(
            actor_account_id=student_account.id,
            class_record_id=record.id,
            feeling=StudentFeedback.Feeling.MODERATE,
        ),
        lambda: create_student_feedback(
            actor_account_id=student_account.id,
            class_record_id=record.id,
            feeling=StudentFeedback.Feeling.HARD,
        ),
    ])
    assert sorted(code for code, _ in results) == ["ok", "student_feedback_exists"]
    assert StudentFeedback.objects.filter(class_record=record).count() == 1


def test_concurrent_report_creation_allocates_distinct_versions():
    _, _, _, trainer, _, student, _, _, _ = _result_fixture()
    today = timezone.localdate()
    values = {
        "student_id": student.id,
        "start_date": today - timedelta(days=28),
        "end_date": today,
    }
    results = _run_concurrently([
        lambda: create_stage_report(actor_account_id=trainer.id, **values),
        lambda: create_stage_report(actor_account_id=trainer.id, **values),
    ])
    assert [code for code, _ in results] == ["ok", "ok"]
    assert set(StageReport.objects.filter(student=student).values_list("version", flat=True)) == {1, 2}
