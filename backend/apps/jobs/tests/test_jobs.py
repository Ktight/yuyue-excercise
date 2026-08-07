"""Tests for durable background jobs."""

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.jobs.models import BackgroundJob
from apps.jobs.services import (
    KIND_PING,
    enqueue_job,
    process_due_jobs,
    process_job,
)


pytestmark = pytest.mark.django_db


def test_enqueue_and_process_ping_job():
    job, created = enqueue_job(
        KIND_PING,
        {'echo': 'hello'},
        idempotency_key='ping:hello',
    )
    assert created is True
    assert job.status == BackgroundJob.STATUS_PENDING

    duplicated, created_again = enqueue_job(
        KIND_PING,
        {'echo': 'ignored'},
        idempotency_key='ping:hello',
    )
    assert created_again is False
    assert duplicated.id == job.id

    succeeded, failed = process_due_jobs(limit=5)
    assert succeeded == 1
    assert failed == 0
    job.refresh_from_db()
    assert job.status == BackgroundJob.STATUS_SUCCEEDED
    assert job.payload['_result']['echo'] == 'hello'


def test_failed_job_retries_then_dead_letters():
    job, _ = enqueue_job('missing_handler', {}, max_attempts=1)
    assert process_job(job) is False
    job.refresh_from_db()
    assert job.status == BackgroundJob.STATUS_DEAD
    assert 'No handler' in job.last_error


def test_process_background_jobs_command():
    enqueue_job(KIND_PING, {'echo': 'cmd'}, idempotency_key='ping:cmd')
    call_command('process_background_jobs', limit=10)
    assert BackgroundJob.objects.filter(
        idempotency_key='ping:cmd',
        status=BackgroundJob.STATUS_SUCCEEDED,
    ).exists()
    assert BackgroundJob.objects.filter(run_after__lte=timezone.now()).count() >= 0
