from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.db import DatabaseError, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ServiceUnavailableError, ValidationError
from application.media_references import build_image_thumbnail
from application.ports import StorageUnavailableError
from apps.accounts.models import UserAccount
from apps.training.models import ClassMedia, ClassRecord, MediaStorageOperation


LEASE = timedelta(minutes=1)
_UNSET = object()


def _annotations(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"version", "shapes"} or value["version"] != 1 or not isinstance(value["shapes"], list):
        raise ValidationError(details={"field": "annotations", "code": "invalid_shape"})
    for shape in value["shapes"]:
        if not isinstance(shape, dict) or shape.get("kind") not in {"point", "line", "rect"}:
            raise ValidationError(details={"field": "annotations", "code": "invalid_shape"})
        allowed = {
            "point": {"kind", "x", "y", "label"},
            "line": {"kind", "x1", "y1", "x2", "y2", "label"},
            "rect": {"kind", "x", "y", "width", "height", "label"},
        }[shape["kind"]]
        if set(shape) - allowed or ("label" in shape and not isinstance(shape["label"], str)):
            raise ValidationError(details={"field": "annotations", "code": "invalid_shape"})
        required = allowed - {"kind", "label"}
        if not required.issubset(shape) or any(
            isinstance(shape[key], bool) or not isinstance(shape[key], (int, float)) or not 0 <= shape[key] <= 1
            for key in required
        ):
            raise ValidationError(details={"field": "annotations", "code": "invalid_shape"})
    return value


def _context(*, actor_account_id: int, record_id: int, write: bool):
    actor = UserAccount.objects.filter(id=actor_account_id, status=UserAccount.Status.ACTIVE).first()
    record = ClassRecord.objects.select_related("student", "schedule").filter(id=record_id).first()
    if actor is None or record is None:
        raise NotFoundError(details={"resource": "class_record", "id": record_id})
    if write:
        if actor.platform_role != UserAccount.PlatformRole.TRAINER or actor.id != record.trainer_id:
            raise PermissionDenied()
        return actor, record
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return actor, record
    if actor.company_id != record.company_id:
        raise PermissionDenied()
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return actor, record
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and actor.primary_store_id == record.store_id:
        return actor, record
    if actor.platform_role == UserAccount.PlatformRole.TRAINER and (
        actor.id == record.trainer_id or actor.id == record.student.primary_trainer_id
    ):
        return actor, record
    if actor.platform_role == UserAccount.PlatformRole.STUDENT and (
        record.student.account_id == actor.id and record.status == ClassRecord.Status.COMPLETED
    ):
        return actor, record
    raise PermissionDenied()


def _mark_pending(operation_ids: list[int], code: str):
    MediaStorageOperation.objects.filter(id__in=operation_ids).update(
        state=MediaStorageOperation.State.PENDING,
        next_attempt_at=timezone.now(), attempts=1, last_error=code,
        updated_at=timezone.now(),
    )


def upload_class_media(
    *, actor_account_id: int, record_id: int, media_type: str,
    content_type: str, original_filename: str, file_size: int, stream, storage,
) -> ClassMedia:
    if media_type not in ClassMedia.MediaType.values or content_type not in settings.MEDIA_STORAGE.allowed_mime_types:
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    if type(file_size) is not int or not 0 < file_size <= 10 * 1024 * 1024:
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    thumbnail = thumbnail_size = None
    if media_type == ClassMedia.MediaType.IMAGE:
        thumbnail, thumbnail_size, _ = build_image_thumbnail(stream)
    with transaction.atomic():
        actor, record = _context(actor_account_id=actor_account_id, record_id=record_id, write=True)
        current = ClassMedia.objects.filter(class_record=record).count()
        pending = MediaStorageOperation.objects.filter(
            class_record=record, operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
        ).count()
        if current + pending >= settings.MEDIA_STORAGE.max_items_per_record:
            raise ConflictError(code="media_limit_reached", message="课时档案媒体数量已达上限。")
        token = uuid4().hex
        original_key = f"class-records/{record.id}/{token}"
        thumbnail_key = f"class-thumbnails/{record.id}/{token}" if thumbnail else None
        lease = timezone.now() + LEASE
        operations = [MediaStorageOperation.objects.create(
            company_id=record.company_id, class_record=record,
            operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
            state=MediaStorageOperation.State.PROCESSING, storage_key=key,
            next_attempt_at=lease,
        ) for key in [original_key, thumbnail_key] if key]
    try:
        storage.put(storage_key=original_key, stream=stream, size=file_size, content_type=content_type)
        if thumbnail_key:
            storage.put(storage_key=thumbnail_key, stream=thumbnail, size=thumbnail_size, content_type="image/jpeg")
    except StorageUnavailableError:
        _mark_pending([item.id for item in operations], "media_storage_unavailable")
        raise ServiceUnavailableError(code="media_storage_unavailable", message="媒体存储暂时不可用。") from None
    except ValueError as error:
        _mark_pending([item.id for item in operations], "invalid_media_stream")
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。") from None
    try:
        with transaction.atomic():
            actor, record = _context(actor_account_id=actor_account_id, record_id=record_id, write=True)
            if ClassMedia.objects.filter(class_record=record).count() >= settings.MEDIA_STORAGE.max_items_per_record:
                raise ConflictError(code="media_limit_reached", message="课时档案媒体数量已达上限。")
            item = ClassMedia.objects.create(
                class_record=record, media_type=media_type, storage_key=original_key,
                thumbnail_storage_key=thumbnail_key, original_filename=original_filename,
                content_type=content_type, file_size=file_size, uploaded_by=actor,
                sort_order=ClassMedia.objects.filter(class_record=record).count(),
                storage_state=ClassMedia.StorageState.AVAILABLE,
            )
            MediaStorageOperation.objects.filter(id__in=[op.id for op in operations]).delete()
            return item
    except DatabaseError:
        _mark_pending([item.id for item in operations], "media_persistence_unavailable")
        raise ServiceUnavailableError(code="media_persistence_unavailable", message="媒体持久化暂时不可用。") from None


def signed_class_media(*, actor_account_id: int, record_id: int, media_id: int, storage) -> dict:
    _, record = _context(actor_account_id=actor_account_id, record_id=record_id, write=False)
    item = ClassMedia.objects.filter(
        id=media_id, class_record=record, storage_state=ClassMedia.StorageState.AVAILABLE,
    ).first()
    if item is None:
        raise NotFoundError(details={"resource": "class_media", "id": media_id})
    try:
        original = storage.temporary_get_url(
            storage_key=item.storage_key, ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
        )
        thumbnail = storage.temporary_get_url(
            storage_key=item.thumbnail_storage_key, ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
        ) if item.thumbnail_storage_key else None
    except (StorageUnavailableError, FileNotFoundError):
        raise ServiceUnavailableError(code="media_storage_unavailable", message="媒体存储暂时不可用。") from None
    return {
        "access_url": original.access_url,
        "thumbnail_access_url": thumbnail.access_url if thumbnail else None,
        "expires_at": min(original.expires_at, thumbnail.expires_at) if thumbnail else original.expires_at,
    }


@transaction.atomic
def update_class_media(
    *, actor_account_id: int, record_id: int, media_id: int,
    caption: str | None = None, annotations=_UNSET, sort_order: int | None = None,
) -> ClassMedia:
    _, record = _context(actor_account_id=actor_account_id, record_id=record_id, write=True)
    item = ClassMedia.objects.select_for_update().filter(id=media_id, class_record=record).first()
    if item is None:
        raise NotFoundError(details={"resource": "class_media", "id": media_id})
    if item.storage_state != ClassMedia.StorageState.AVAILABLE:
        raise ConflictError(code="media_operation_in_progress", message="媒体存储操作正在处理中。")
    if caption is not None:
        item.caption = caption.strip()
    if annotations is not _UNSET:
        if item.media_type != ClassMedia.MediaType.IMAGE:
            raise ValidationError(details={"field": "annotations", "code": "image_only"})
        item.annotations = _annotations(annotations)
    if sort_order is not None:
        item.sort_order = sort_order
    item.full_clean()
    item.save()
    return item


def delete_class_media(*, actor_account_id: int, record_id: int, media_id: int, storage) -> None:
    with transaction.atomic():
        _, record = _context(actor_account_id=actor_account_id, record_id=record_id, write=True)
        item = ClassMedia.objects.select_for_update().filter(id=media_id, class_record=record).first()
        if item is None:
            raise NotFoundError(details={"resource": "class_media", "id": media_id})
        if item.storage_state != ClassMedia.StorageState.AVAILABLE:
            raise ConflictError(code="media_operation_in_progress", message="媒体存储操作正在处理中。")
        item.storage_state = ClassMedia.StorageState.PENDING_DELETE
        item.save(update_fields=["storage_state", "updated_at"])
        operations = [MediaStorageOperation.objects.create(
            company_id=record.company_id, class_record=record, class_media=item,
            operation_type=MediaStorageOperation.OperationType.DELETE,
            state=MediaStorageOperation.State.PROCESSING, storage_key=key,
            next_attempt_at=timezone.now() + LEASE,
        ) for key in [item.storage_key, item.thumbnail_storage_key] if key]
    try:
        for operation in operations:
            storage.delete(storage_key=operation.storage_key)
    except StorageUnavailableError:
        _mark_pending([item.id for item in operations], "media_storage_unavailable")
        raise ServiceUnavailableError(code="media_storage_unavailable", message="媒体存储暂时不可用。") from None
    with transaction.atomic():
        MediaStorageOperation.objects.filter(id__in=[op.id for op in operations]).delete()
        ClassMedia.objects.filter(id=media_id, storage_state=ClassMedia.StorageState.PENDING_DELETE).delete()
