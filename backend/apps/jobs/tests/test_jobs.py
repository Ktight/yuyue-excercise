"""Tests for durable background jobs."""

from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.jobs.models import BackgroundJob
from apps.jobs.services import (
    KIND_CLEANUP_ORPHAN_MEDIA,
    KIND_PING,
    KIND_PURGE_REGISTRATION_ARTIFACTS,
    enqueue_job,
    enqueue_maintenance_jobs,
    process_due_jobs,
    process_job,
    reclaim_stale_running_jobs,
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


def test_reclaim_stale_running_jobs_for_retry():
    job, _ = enqueue_job(KIND_PING, {'echo': 'stale'}, idempotency_key='ping:stale')
    job.status = BackgroundJob.STATUS_RUNNING
    job.locked_at = timezone.now() - timedelta(seconds=1200)
    job.attempts = 1
    job.max_attempts = 5
    job.save(
        update_fields=[
            'status',
            'locked_at',
            'attempts',
            'max_attempts',
            'updated_at',
        ]
    )

    reclaimed = reclaim_stale_running_jobs(stale_after_seconds=900)
    assert reclaimed == 1
    job.refresh_from_db()
    assert job.status == BackgroundJob.STATUS_FAILED
    assert 'reclaimed' in job.last_error


def test_reclaim_stale_running_jobs_dead_letters_at_max_attempts():
    job, _ = enqueue_job(KIND_PING, {'echo': 'dead'}, idempotency_key='ping:dead')
    job.status = BackgroundJob.STATUS_RUNNING
    job.locked_at = timezone.now() - timedelta(seconds=1200)
    job.attempts = 5
    job.max_attempts = 5
    job.save(
        update_fields=[
            'status',
            'locked_at',
            'attempts',
            'max_attempts',
            'updated_at',
        ]
    )

    reclaimed = reclaim_stale_running_jobs(stale_after_seconds=60)
    assert reclaimed == 1
    job.refresh_from_db()
    assert job.status == BackgroundJob.STATUS_DEAD


def test_enqueue_maintenance_jobs_are_idempotent_per_day():
    first = enqueue_maintenance_jobs()
    second = enqueue_maintenance_jobs()
    assert first['cleanup_orphan_media'][1] is True
    assert second['cleanup_orphan_media'][1] is False
    assert first['purge_registration_artifacts'][1] is True
    assert second['purge_registration_artifacts'][1] is False
    assert BackgroundJob.objects.filter(kind=KIND_CLEANUP_ORPHAN_MEDIA).count() == 1
    assert (
        BackgroundJob.objects.filter(kind=KIND_PURGE_REGISTRATION_ARTIFACTS).count()
        == 1
    )


def test_process_due_jobs_can_enqueue_maintenance():
    process_due_jobs(limit=1, enqueue_maintenance=True)
    kinds = set(
        BackgroundJob.objects.filter(
            kind__in=[
                KIND_CLEANUP_ORPHAN_MEDIA,
                KIND_PURGE_REGISTRATION_ARTIFACTS,
            ]
        ).values_list('kind', flat=True)
    )
    assert KIND_CLEANUP_ORPHAN_MEDIA in kinds
    assert KIND_PURGE_REGISTRATION_ARTIFACTS in kinds


def test_purge_registration_artifacts_handler_accepts_audit_days():
    from apps.jobs.services import handle_purge_registration_artifacts

    result = handle_purge_registration_artifacts({'audit_days': 30})
    assert result['purged'] is True
    assert result['audit_days'] == 30

    legacy = handle_purge_registration_artifacts({'days': 45})
    assert legacy['audit_days'] == 45
