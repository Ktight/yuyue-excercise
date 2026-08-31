"""Persistent retry workflow for non-atomic media storage side effects."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.db import models, transaction
from django.utils import timezone

from application.commands.training import (
    _finalize_media_delete,
    _mark_media_operation_failed,
    _media_operation_barrier,
)
from application.errors import ConflictError
from application.ports import FileStoragePort, StorageUnavailableError
from apps.training.models import ClassMedia, MediaReference, MediaStorageOperation, TrainingRecordMedia
from apps.training.rules import media_storage_operation_is_due
from apps.training.selectors import (
    due_media_storage_operations,
    locked_media_storage_operations,
    locked_training_record_media,
)


Clock = Callable[[], datetime]
_LEASE = timedelta(minutes=1)


@dataclass(frozen=True)
class MediaStorageRetryResult:
    operation_id: int
    status: str
    error_code: str = ""


@dataclass(frozen=True)
class MediaStorageClaim:
    operation_id: int
    lease_until: datetime


def _aware_now(clock: Clock) -> datetime:
    now = clock()
    if not timezone.is_aware(now):
        raise ValueError("Media retry clock must return an aware datetime.")
    return now


def _claim_due_operations(
    *, batch_size: int, clock: Clock
) -> tuple[MediaStorageClaim, ...]:
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")
    now = _aware_now(clock)
    with transaction.atomic():
        operations = due_media_storage_operations(now=now, limit=batch_size)
        for operation in operations:
            operation.state = MediaStorageOperation.State.PROCESSING
            operation.next_attempt_at = now + _LEASE
            operation.last_error = ""
            operation.save(
                update_fields=["state", "next_attempt_at", "last_error", "updated_at"]
            )
        return tuple(
            MediaStorageClaim(operation.id, operation.next_attempt_at)
            for operation in operations
        )


def _due_operation_ids(*, batch_size: int, clock: Clock) -> tuple[int, ...]:
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")
    now = _aware_now(clock)
    with transaction.atomic():
        return tuple(
            operation.id
            for operation in due_media_storage_operations(now=now, limit=batch_size)
        )


def _claim_due_operation(
    *, operation_id: int, clock: Clock
) -> MediaStorageClaim | None:
    now = _aware_now(clock)
    with transaction.atomic():
        operation = _locked_operation(operation_id)
        if operation is None or not media_storage_operation_is_due(
            state=operation.state,
            next_attempt_at=operation.next_attempt_at,
            now=now,
        ):
            return None
        operation.state = MediaStorageOperation.State.PROCESSING
        operation.next_attempt_at = now + _LEASE
        operation.last_error = ""
        operation.save(
            update_fields=["state", "next_attempt_at", "last_error", "updated_at"]
        )
        return MediaStorageClaim(operation.id, operation.next_attempt_at)


def _locked_operation(operation_id: int) -> MediaStorageOperation | None:
    operations = locked_media_storage_operations(operation_ids=[operation_id])
    return operations[0] if operations else None


def _upload_cleanup_has_valid_reference(operation: MediaStorageOperation) -> bool:
    if operation.media_reference_id is not None:
        reference = MediaReference.objects.filter(
            id=operation.media_reference_id,
            state__in=(MediaReference.State.AVAILABLE, MediaReference.State.PENDING_DELETE),
        ).first()
        return reference is not None and operation.storage_key in {
            reference.storage_key,
            reference.thumbnail_storage_key,
        }
    if operation.class_record_id is not None:
        return ClassMedia.objects.filter(
            class_record_id=operation.class_record_id,
            storage_state__in=(ClassMedia.StorageState.AVAILABLE, ClassMedia.StorageState.PENDING_DELETE),
        ).filter(
            models.Q(storage_key=operation.storage_key) | models.Q(thumbnail_storage_key=operation.storage_key)
        ).exists()
    return TrainingRecordMedia.objects.filter(
        storage_key=operation.storage_key,
        storage_state__in=(
            TrainingRecordMedia.StorageState.READY,
            TrainingRecordMedia.StorageState.PENDING_DELETE,
        ),
    ).exists()


def _claim_is_current(
    operation: MediaStorageOperation, claim: MediaStorageClaim
) -> bool:
    return (
        operation.state == MediaStorageOperation.State.PROCESSING
        and operation.next_attempt_at == claim.lease_until
    )


def _finish_upload_cleanup_without_storage(operation_id: int) -> bool:
    with transaction.atomic():
        operation = _locked_operation(operation_id)
        if operation is None:
            return True
        if (
            operation.operation_type
            != MediaStorageOperation.OperationType.UPLOAD_CLEANUP
            or (operation.record_id is None and operation.media_reference_id is None and operation.class_record_id is None)
        ):
            return False
        if not _upload_cleanup_has_valid_reference(operation):
            return False
        operation.delete()
        return True


def _delete_upload_cleanup_object(
    *, claim: MediaStorageClaim, storage: FileStoragePort
) -> bool:
    with transaction.atomic():
        operation = _locked_operation(claim.operation_id)
        if operation is None:
            return True
        if (
            not _claim_is_current(operation, claim)
            or
            operation.operation_type
            != MediaStorageOperation.OperationType.UPLOAD_CLEANUP
            or (operation.record_id is None and operation.media_reference_id is None and operation.class_record_id is None)
            or _upload_cleanup_has_valid_reference(operation)
        ):
            return False
        storage_key = operation.storage_key
    storage.delete(storage_key=storage_key)
    with transaction.atomic():
        operation = _locked_operation(claim.operation_id)
        if operation is None:
            return True
        if not _claim_is_current(operation, claim):
            return False
        if _upload_cleanup_has_valid_reference(operation):
            operation.delete()
            return True
        media_reference_id = operation.media_reference_id
        operation.delete()
        if media_reference_id is not None and not MediaStorageOperation.objects.filter(
            media_reference_id=media_reference_id,
            operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
        ).exists():
            MediaReference.objects.filter(
                id=media_reference_id,
                state__in=(
                    MediaReference.State.UPLOADING,
                    MediaReference.State.UPLOAD_FAILED,
                ),
            ).delete()
    return True


def _delete_operation_is_valid(operation: MediaStorageOperation) -> bool:
    if operation.media_reference_id is not None:
        reference = MediaReference.objects.filter(
            id=operation.media_reference_id,
            state=MediaReference.State.PENDING_DELETE,
        ).first()
        return reference is not None and operation.storage_key in {
            reference.storage_key,
            reference.thumbnail_storage_key,
        }
    if operation.class_media_id is not None:
        media = ClassMedia.objects.filter(id=operation.class_media_id).first()
        return (
            media is not None
            and operation.class_record_id == media.class_record_id
            and operation.storage_key in {media.storage_key, media.thumbnail_storage_key}
            and media.storage_state == ClassMedia.StorageState.PENDING_DELETE
        )
    if (
        operation.operation_type != MediaStorageOperation.OperationType.DELETE
        or operation.record_id is None
        or operation.media_id is None
    ):
        return False
    media_rows = locked_training_record_media(media_ids=[operation.media_id])
    if not media_rows:
        return False
    media = media_rows[0]
    return (
        media.record_id == operation.record_id
        and media.storage_key == operation.storage_key
        and media.storage_state == TrainingRecordMedia.StorageState.PENDING_DELETE
    )


def _retry_one(
    *, claim: MediaStorageClaim, storage: FileStoragePort, clock: Clock
) -> MediaStorageRetryResult:
    operation_id = claim.operation_id
    with transaction.atomic():
        operation = _locked_operation(operation_id)
        if operation is None:
            return MediaStorageRetryResult(
                operation_id, "skipped", "media_lease_lost"
            )
        if not _claim_is_current(operation, claim):
            return MediaStorageRetryResult(
                operation_id, "skipped", "media_lease_lost"
            )
        operation_type = operation.operation_type
        if operation_type == MediaStorageOperation.OperationType.UPLOAD_CLEANUP:
            if _upload_cleanup_has_valid_reference(operation):
                operation.delete()
                return MediaStorageRetryResult(operation_id, "completed")
        elif operation_type == MediaStorageOperation.OperationType.DELETE:
            if not _delete_operation_is_valid(operation):
                _mark_media_operation_failed(
                    operation_id=operation_id,
                    error_code="media_operation_invalid",
                    clock=clock,
                    expected_lease_until=claim.lease_until,
                )
                return MediaStorageRetryResult(
                    operation_id, "failed", "media_operation_invalid"
                )
        else:
            return MediaStorageRetryResult(
                operation_id, "failed", "media_operation_invalid"
            )

    try:
        if operation_type == MediaStorageOperation.OperationType.UPLOAD_CLEANUP:
            completed = _delete_upload_cleanup_object(
                claim=claim, storage=storage
            )
            if not completed:
                return MediaStorageRetryResult(
                    operation_id, "skipped", "media_lease_lost"
                )
        else:
            storage.delete(storage_key=operation.storage_key)
            if operation.media_reference_id is not None:
                with transaction.atomic():
                    current = _locked_operation(operation_id)
                    if current is None or not _claim_is_current(current, claim):
                        return MediaStorageRetryResult(operation_id, "skipped", "media_lease_lost")
                    reference = MediaReference.objects.select_for_update().filter(
                        id=current.media_reference_id,
                        state=MediaReference.State.PENDING_DELETE,
                    ).first()
                    media_reference_id = current.media_reference_id
                    current.delete()
                    if reference is not None and not MediaStorageOperation.objects.filter(
                        media_reference_id=media_reference_id,
                        operation_type=MediaStorageOperation.OperationType.DELETE,
                    ).exists():
                        reference.delete()
            elif operation.class_media_id is not None:
                with transaction.atomic():
                    current = _locked_operation(operation_id)
                    if current is None or not _claim_is_current(current, claim):
                        return MediaStorageRetryResult(operation_id, "skipped", "media_lease_lost")
                    class_media_id = current.class_media_id
                    current.delete()
                    if not MediaStorageOperation.objects.filter(
                        class_media_id=class_media_id,
                        operation_type=MediaStorageOperation.OperationType.DELETE,
                    ).exists():
                        ClassMedia.objects.filter(
                            id=class_media_id,
                            storage_state=ClassMedia.StorageState.PENDING_DELETE,
                        ).delete()
            else:
                _finalize_media_delete(
                    operation_id=operation_id,
                    expected_lease_until=claim.lease_until,
                )
    except StorageUnavailableError:
        marked = _mark_media_operation_failed(
            operation_id=operation_id,
            error_code="media_storage_unavailable",
            clock=clock,
            expected_lease_until=claim.lease_until,
        )
        if not marked:
            return MediaStorageRetryResult(
                operation_id, "skipped", "media_lease_lost"
            )
        return MediaStorageRetryResult(
            operation_id, "failed", "media_storage_unavailable"
        )
    except ConflictError as error:
        if error.code == "media_operation_changed":
            return MediaStorageRetryResult(
                operation_id, "skipped", "media_lease_lost"
            )
        raise
    return MediaStorageRetryResult(operation_id, "completed")


def retry_due_media_storage_operations(
    *, storage: FileStoragePort, batch_size: int = 20,
    clock: Clock = timezone.now,
) -> tuple[MediaStorageRetryResult, ...]:
    operation_ids = _due_operation_ids(batch_size=batch_size, clock=clock)
    results = []
    for operation_id in operation_ids:
        with _media_operation_barrier(operation_id, wait=False) as acquired:
            if not acquired:
                results.append(
                    MediaStorageRetryResult(
                        operation_id, "skipped", "media_operation_in_flight"
                    )
                )
                continue
            claim = _claim_due_operation(operation_id=operation_id, clock=clock)
            if claim is None:
                results.append(
                    MediaStorageRetryResult(
                        operation_id, "skipped", "media_lease_lost"
                    )
                )
                continue
            try:
                results.append(
                    _retry_one(claim=claim, storage=storage, clock=clock)
                )
            except Exception:
                marked = _mark_media_operation_failed(
                    operation_id=claim.operation_id,
                    error_code="media_operation_failed",
                    clock=clock,
                    expected_lease_until=claim.lease_until,
                )
                results.append(
                    MediaStorageRetryResult(
                        claim.operation_id,
                        "failed" if marked else "skipped",
                        "media_operation_failed" if marked else "media_lease_lost",
                    )
                )
    return tuple(results)
