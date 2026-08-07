"""Enqueue and process durable background jobs."""

from __future__ import annotations

import logging
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.jobs.models import BackgroundJob


logger = logging.getLogger('yuyuelian.jobs')

KIND_PING = 'ping'
KIND_GENERATE_THUMBNAIL = 'generate_thumbnail'
KIND_PURGE_REGISTRATION_ARTIFACTS = 'purge_registration_artifacts'
KIND_CLEANUP_ORPHAN_MEDIA = 'cleanup_orphan_media'

HANDLERS = {}


def register_handler(kind):
    def decorator(func):
        HANDLERS[kind] = func
        return func

    return decorator


def enqueue_job(
    kind,
    payload=None,
    *,
    idempotency_key='',
    run_after=None,
    max_attempts=5,
):
    """Create a pending job, or return the existing one for the same key."""
    payload = payload or {}
    run_after = run_after or timezone.now()
    if idempotency_key:
        existing = BackgroundJob.objects.filter(
            kind=kind,
            idempotency_key=idempotency_key,
        ).first()
        if existing is not None:
            return existing, False
    try:
        job = BackgroundJob.objects.create(
            kind=kind,
            payload=payload,
            idempotency_key=idempotency_key or '',
            run_after=run_after,
            max_attempts=max_attempts,
        )
    except IntegrityError:
        job = BackgroundJob.objects.get(
            kind=kind,
            idempotency_key=idempotency_key,
        )
        return job, False
    return job, True


@register_handler(KIND_PING)
def handle_ping(payload):
    return {'pong': True, 'echo': payload.get('echo')}


@register_handler(KIND_GENERATE_THUMBNAIL)
def handle_generate_thumbnail(payload):
    from apps.training.models import UploadedMediaAsset
    from utils.storage import generate_thumbnail, get_media_storage, get_public_media_url

    asset_id = payload['asset_id']
    asset = UploadedMediaAsset.objects.get(pk=asset_id)
    if asset.media_type != 'image':
        return {'skipped': True, 'reason': 'not_image'}
    if asset.thumbnail_url:
        return {'skipped': True, 'reason': 'already_has_thumbnail'}

    storage = get_media_storage()
    try:
        image_path = storage.path(asset.storage_name)
    except NotImplementedError as exc:
        raise RuntimeError('Object storage path() is unavailable for thumbnails.') from exc
    relative_url = generate_thumbnail(image_path)
    asset.thumbnail_url = get_public_media_url(relative_url)
    asset.save(update_fields=['thumbnail_url', 'updated_at'])
    return {'thumbnail_url': asset.thumbnail_url}


@register_handler(KIND_PURGE_REGISTRATION_ARTIFACTS)
def handle_purge_registration_artifacts(payload):
    from django.core.management import call_command

    # Accept both audit_days (canonical) and legacy days.
    audit_days = int(payload.get('audit_days', payload.get('days', 365)))
    call_command(
        'purge_registration_artifacts',
        audit_days=audit_days,
        verbosity=0,
    )
    return {'purged': True, 'audit_days': audit_days}


@register_handler(KIND_CLEANUP_ORPHAN_MEDIA)
def handle_cleanup_orphan_media(payload):
    from apps.training.models import ClassMedia, UploadedMediaAsset
    from utils.storage import get_media_storage

    dry_run = bool(payload.get('dry_run', True))
    older_than_hours = int(payload.get('older_than_hours', 24))
    cutoff = timezone.now() - timedelta(hours=older_than_hours)
    attached_ids = ClassMedia.objects.exclude(
        upload_asset_id=None
    ).values_list('upload_asset_id', flat=True)
    orphans = UploadedMediaAsset.objects.filter(
        created_at__lt=cutoff,
    ).exclude(id__in=attached_ids)
    count = orphans.count()
    if dry_run:
        return {'dry_run': True, 'orphan_count': count}

    storage = get_media_storage()
    deleted = 0
    for asset in orphans.iterator():
        try:
            storage.delete(asset.storage_name)
        except Exception:  # noqa: BLE001 - continue deleting remaining orphans
            logger.exception('failed deleting orphan media %s', asset.id)
        asset.delete()
        deleted += 1
    return {'dry_run': False, 'deleted': deleted}


def _backoff_seconds(attempts):
    return min(2 ** max(attempts, 1), 3600)


def reclaim_stale_running_jobs(*, stale_after_seconds=None):
    """Requeue jobs stuck in running after a worker crash/timeout."""
    from django.conf import settings

    if stale_after_seconds is None:
        stale_after_seconds = int(
            getattr(settings, 'BACKGROUND_JOB_LOCK_STALE_SECONDS', 900)
        )
    cutoff = timezone.now() - timedelta(seconds=max(stale_after_seconds, 1))
    reclaimed = 0
    with transaction.atomic():
        queryset = (
            BackgroundJob.objects.select_for_update(skip_locked=True)
            .filter(
                status=BackgroundJob.STATUS_RUNNING,
                locked_at__lte=cutoff,
            )
            .order_by('locked_at', 'id')
        )
        for job in queryset:
            if job.attempts >= job.max_attempts:
                job.status = BackgroundJob.STATUS_DEAD
                job.finished_at = timezone.now()
                job.last_error = (
                    job.last_error
                    or 'Job lock expired after max attempts; marked dead.'
                )
                job.save(
                    update_fields=[
                        'status',
                        'finished_at',
                        'last_error',
                        'updated_at',
                    ]
                )
            else:
                job.status = BackgroundJob.STATUS_FAILED
                job.run_after = timezone.now()
                job.last_error = (
                    job.last_error or 'Job lock expired; reclaimed for retry.'
                )
                job.finished_at = None
                job.save(
                    update_fields=[
                        'status',
                        'run_after',
                        'last_error',
                        'finished_at',
                        'updated_at',
                    ]
                )
            reclaimed += 1
    return reclaimed


def enqueue_maintenance_jobs(*, now=None):
    """Enqueue daily cleanup/purge jobs with stable idempotency keys."""
    now = now or timezone.now()
    day_key = now.date().isoformat()
    results = {}
    results['cleanup_orphan_media'] = enqueue_job(
        KIND_CLEANUP_ORPHAN_MEDIA,
        {'dry_run': False, 'older_than_hours': 24},
        idempotency_key=f'cleanup_orphan_media:{day_key}',
        run_after=now,
        max_attempts=3,
    )
    results['purge_registration_artifacts'] = enqueue_job(
        KIND_PURGE_REGISTRATION_ARTIFACTS,
        {'audit_days': 365},
        idempotency_key=f'purge_registration_artifacts:{day_key}',
        run_after=now,
        max_attempts=3,
    )
    return results


def claim_jobs(limit=10):
    """Claim due pending/failed jobs for processing."""
    now = timezone.now()
    claimed = []
    with transaction.atomic():
        queryset = (
            BackgroundJob.objects.select_for_update(skip_locked=True)
            .filter(
                status__in=[
                    BackgroundJob.STATUS_PENDING,
                    BackgroundJob.STATUS_FAILED,
                ],
                run_after__lte=now,
            )
            .order_by('run_after', 'id')[:limit]
        )
        for job in queryset:
            job.status = BackgroundJob.STATUS_RUNNING
            job.locked_at = now
            job.attempts += 1
            job.save(
                update_fields=['status', 'locked_at', 'attempts', 'updated_at']
            )
            claimed.append(job.pk)
    return list(
        BackgroundJob.objects.filter(pk__in=claimed).order_by('run_after', 'id')
    )


def process_job(job):
    handler = HANDLERS.get(job.kind)
    if handler is None:
        job.status = BackgroundJob.STATUS_DEAD
        job.last_error = f'No handler registered for kind={job.kind}'
        job.finished_at = timezone.now()
        job.save(update_fields=['status', 'last_error', 'finished_at', 'updated_at'])
        return False

    try:
        result = handler(job.payload or {})
        job.status = BackgroundJob.STATUS_SUCCEEDED
        job.last_error = ''
        job.finished_at = timezone.now()
        job.payload = {
            **(job.payload or {}),
            '_result': result,
        }
        job.save(
            update_fields=[
                'status',
                'last_error',
                'finished_at',
                'payload',
                'updated_at',
            ]
        )
        return True
    except Exception as exc:  # noqa: BLE001 - persist failure for retry/dead-letter
        logger.exception('background job failed id=%s kind=%s', job.id, job.kind)
        if job.attempts >= job.max_attempts:
            job.status = BackgroundJob.STATUS_DEAD
            job.finished_at = timezone.now()
        else:
            job.status = BackgroundJob.STATUS_FAILED
            job.run_after = timezone.now() + timedelta(
                seconds=_backoff_seconds(job.attempts)
            )
            job.finished_at = None
        job.last_error = str(exc)[:2000]
        job.save(
            update_fields=[
                'status',
                'last_error',
                'finished_at',
                'run_after',
                'updated_at',
            ]
        )
        return False


def process_due_jobs(*, limit=10, enqueue_maintenance=False):
    """Claim and process a batch of due jobs. Returns (succeeded, failed)."""
    reclaim_stale_running_jobs()
    if enqueue_maintenance:
        enqueue_maintenance_jobs()
    succeeded = 0
    failed = 0
    for job in claim_jobs(limit=limit):
        if process_job(job):
            succeeded += 1
        else:
            failed += 1
    return succeeded, failed
