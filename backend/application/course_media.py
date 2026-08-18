from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from application.errors import ApplicationError, ConflictError, NotFoundError, PermissionDenied
from application.ports import FileStoragePort, StorageUnavailableError
from application.queries.scheduling import get_course
from apps.accounts.models import Role
from apps.accounts.selectors import locked_accounts, role_codes_for_account
from apps.scheduling.models import CourseMedia
from apps.scheduling.selectors import course_media, locked_course_media, locked_courses


class CourseMediaStorageUnavailable(ApplicationError):
    code = "media_storage_unavailable"
    default_message = "媒体存储暂时不可用。"


@dataclass(frozen=True)
class CourseMediaView:
    id: int
    course_id: int
    media_type: str
    access_url: str
    expires_at: datetime
    original_filename: str
    file_size: int
    uploaded_by_id: int
    sort_order: int
    created_at: datetime
    updated_at: datetime


def _owner_locked(actor_account_id: int):
    accounts = locked_accounts(account_ids=[actor_account_id])
    if not accounts:
        raise PermissionDenied()
    actor = accounts[0]
    if not actor.is_active or Role.Code.OWNER not in role_codes_for_account(account=actor):
        raise PermissionDenied()
    return actor


def _signed_view(*, item: CourseMedia, storage: FileStoragePort, ttl_seconds: int) -> CourseMediaView:
    try:
        access = storage.temporary_get_url(storage_key=item.storage_key, ttl_seconds=ttl_seconds)
    except StorageUnavailableError:
        raise CourseMediaStorageUnavailable() from None
    return CourseMediaView(
        id=item.id,
        course_id=item.course_id,
        media_type=item.media_type,
        access_url=access.access_url,
        expires_at=access.expires_at,
        original_filename=item.original_filename,
        file_size=item.file_size,
        uploaded_by_id=item.uploaded_by_id,
        sort_order=item.sort_order,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@transaction.atomic
def validate_course_media_write(*, actor_account_id: int, course_id: int) -> None:
    _owner_locked(actor_account_id)
    if not locked_courses(course_ids=[course_id]):
        raise NotFoundError(details={"resource": "course", "id": course_id})


def list_course_media(
    *, actor_account_id: int, course_id: int, storage: FileStoragePort,
    ttl_seconds: int, now: datetime | None = None,
) -> tuple[CourseMediaView, ...]:
    get_course(
        actor_account_id=actor_account_id,
        course_id=course_id,
        now=now or timezone.now(),
    )
    return tuple(
        _signed_view(item=item, storage=storage, ttl_seconds=ttl_seconds)
        for item in course_media(course_id=course_id)
    )


def upload_course_media(
    *, actor_account_id: int, course_id: int, media_type: str,
    original_filename: str, file_size: int, content_type: str, stream,
    storage: FileStoragePort,
) -> int:
    if media_type not in {CourseMedia.MediaType.IMAGE, CourseMedia.MediaType.VIDEO}:
        raise ValueError("unsupported course media type")

    with transaction.atomic():
        _owner_locked(actor_account_id)
        courses = locked_courses(course_ids=[course_id])
        if not courses:
            raise NotFoundError(details={"resource": "course", "id": course_id})
        if CourseMedia.objects.filter(course_id=course_id).count() >= settings.MEDIA_STORAGE.max_items_per_record:
            raise ConflictError(code="media_limit_reached", message="课程媒体数量已达到上限。")

    storage_key = f"courses/{course_id}/{uuid4().hex}"
    try:
        storage.put(
            storage_key=storage_key,
            stream=stream,
            size=file_size,
            content_type=content_type,
        )
    except StorageUnavailableError:
        raise CourseMediaStorageUnavailable() from None

    try:
        with transaction.atomic():
            actor = _owner_locked(actor_account_id)
            courses = locked_courses(course_ids=[course_id])
            if not courses:
                raise NotFoundError(details={"resource": "course", "id": course_id})
            if CourseMedia.objects.filter(course_id=course_id).count() >= settings.MEDIA_STORAGE.max_items_per_record:
                raise ConflictError(code="media_limit_reached", message="课程媒体数量已达到上限。")
            next_order = CourseMedia.objects.filter(course_id=course_id).count()
            item = CourseMedia.objects.create(
                course_id=course_id,
                media_type=media_type,
                storage_key=storage_key,
                original_filename=original_filename,
                file_size=file_size,
                uploaded_by=actor,
                sort_order=next_order,
            )
            return item.id
    except Exception:
        try:
            storage.delete(storage_key=storage_key)
        except StorageUnavailableError:
            pass
        raise


@transaction.atomic
def delete_course_media(
    *, actor_account_id: int, course_id: int, media_id: int,
    storage: FileStoragePort,
) -> None:
    _owner_locked(actor_account_id)
    courses = locked_courses(course_ids=[course_id])
    if not courses:
        raise NotFoundError(details={"resource": "course", "id": course_id})
    items = locked_course_media(media_ids=[media_id])
    if not items or items[0].course_id != course_id:
        raise NotFoundError(details={"resource": "course_media", "id": media_id})
    item = items[0]
    try:
        storage.delete(storage_key=item.storage_key)
    except StorageUnavailableError:
        raise CourseMediaStorageUnavailable() from None
    item.delete()
