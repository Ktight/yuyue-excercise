"""Deep module for private image upload, binding, and temporary access."""

from datetime import timedelta
from io import BytesIO
import re
import uuid
import warnings

from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError

from application.errors import (
    ConflictError,
    NotFoundError,
    PermissionDenied,
    ServiceUnavailableError,
    ValidationError,
)
from application.ports import FileStoragePort, StorageUnavailableError
from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, StudentProfile
from apps.scheduling.models import CourseTemplate
from apps.training.models import MediaReference, MediaStorageOperation
from apps.venues.models import Company


_REFERENCE = re.compile(r"^media:([0-9a-f]{32})$")
_UPLOAD_LEASE = timedelta(minutes=1)
_MAX_IMAGE_PIXELS = 40_000_000
_THUMBNAIL_BOUND = (512, 512)
_THUMBNAIL_MAX_BYTES = 2 * 1024 * 1024


def build_image_thumbnail(stream) -> tuple[BytesIO, int, str]:
    """Decode a validated image and return a bounded, non-animated JPEG preview."""
    position = stream.tell()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(stream) as source:
                width, height = source.size
                if width < 1 or height < 1 or width * height > _MAX_IMAGE_PIXELS:
                    raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
                if getattr(source, "is_animated", False):
                    raise ValidationError(code="invalid_media_file", message="暂不支持动态图。")
                source.load()
                image = ImageOps.exif_transpose(source)
                if image.mode in {"RGBA", "LA"} or (
                    image.mode == "P" and "transparency" in image.info
                ):
                    rgba = image.convert("RGBA")
                    flattened = Image.new("RGB", rgba.size, "white")
                    flattened.paste(rgba, mask=rgba.getchannel("A"))
                    image = flattened
                else:
                    image = image.convert("RGB")
                image.thumbnail(_THUMBNAIL_BOUND, Image.Resampling.LANCZOS)
                output = BytesIO()
                image.save(output, format="JPEG", quality=82, optimize=True)
    except ValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError):
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。") from None
    finally:
        stream.seek(position)
    size = output.tell()
    if not 0 < size <= _THUMBNAIL_MAX_BYTES:
        raise ValidationError(code="invalid_media_file", message="无法生成有效缩略图。")
    output.seek(0)
    return output, size, "image/jpeg"


def _actor(actor_account_id: int) -> UserAccount:
    actor = UserAccount.objects.filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _company(actor: UserAccount, company_id: int | None, purpose: str) -> Company | None:
    if purpose == MediaReference.Purpose.AVATAR and actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        if company_id is not None:
            raise ValidationError(details={"field":"company_id", "code":"super_admin_avatar_has_no_tenant"})
        return None
    target_id = company_id if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN else actor.company_id
    if target_id is None or (company_id is not None and actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN and company_id != actor.company_id):
        raise PermissionDenied()
    company = Company.objects.filter(id=target_id).first()
    if company is None:
        raise NotFoundError(details={"resource":"company", "id":target_id})
    if company.status != Company.Status.ACTIVE:
        raise ConflictError(code="company_disabled", message="公司已停用，不能上传新媒体。")
    return company


def _authorize_purpose(actor: UserAccount, purpose: str) -> None:
    allowed = {
        MediaReference.Purpose.AVATAR: set(UserAccount.PlatformRole.values),
        MediaReference.Purpose.COURSE_TEMPLATE_COVER: {UserAccount.PlatformRole.SUPER_ADMIN, UserAccount.PlatformRole.COMPANY_ADMIN},
        MediaReference.Purpose.BODY_ASSESSMENT: {UserAccount.PlatformRole.COMPANY_ADMIN, UserAccount.PlatformRole.TRAINER},
        MediaReference.Purpose.STUDENT_FEEDBACK: {UserAccount.PlatformRole.STUDENT},
    }
    if purpose not in allowed:
        raise ValidationError(details={"field":"purpose", "code":"invalid_choice"})
    if actor.platform_role not in allowed[purpose]:
        raise PermissionDenied()


def _authorize_object(actor: UserAccount, purpose: str, object_id: int, company_id: int | None, *, write: bool) -> None:
    if purpose == MediaReference.Purpose.AVATAR:
        if write or object_id == actor.id:
            if object_id != actor.id:
                raise PermissionDenied()
            return
        target = UserAccount.objects.filter(id=object_id, status=UserAccount.Status.ACTIVE).first()
        if target is None:
            raise NotFoundError(details={"resource": "account", "id": object_id})
        if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
            return
        if actor.company_id != target.company_id:
            raise PermissionDenied()
        if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
            return
        if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and target.primary_store_id == actor.primary_store_id:
            return
        if actor.platform_role == UserAccount.PlatformRole.TRAINER and StudentProfile.objects.filter(
            account_id=target.id, primary_trainer_id=actor.id
        ).exists():
            return
        raise PermissionDenied()
    if purpose == MediaReference.Purpose.COURSE_TEMPLATE_COVER:
        template = CourseTemplate.objects.filter(id=object_id).first()
        if template is None:
            raise NotFoundError(details={"resource":"course_template", "id":object_id})
        if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN and template.company_id != actor.company_id:
            raise PermissionDenied()
        if company_id != template.company_id:
            raise ValidationError(details={"field":"company_id", "code":"object_company_mismatch"})
        return
    if purpose == MediaReference.Purpose.BODY_ASSESSMENT:
        assessment = BodyAssessment.objects.select_related("student").filter(id=object_id).first()
        if assessment is None:
            raise NotFoundError(details={"resource":"assessment", "id":object_id})
        if company_id != assessment.company_id:
            raise ValidationError(details={"field":"company_id", "code":"object_company_mismatch"})
        if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
            if write:
                raise PermissionDenied()
            return
        if actor.company_id != assessment.company_id:
            raise PermissionDenied()
        if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
            return
        if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
            if write or assessment.student.home_store_id != actor.primary_store_id:
                raise PermissionDenied()
            return
        if actor.platform_role == UserAccount.PlatformRole.TRAINER:
            if assessment.student.primary_trainer_id != actor.id or (write and assessment.recorder_id != actor.id):
                raise PermissionDenied()
            return
        if actor.platform_role == UserAccount.PlatformRole.STUDENT and assessment.student.account_id == actor.id and not write:
            return
        raise PermissionDenied()
    if purpose == MediaReference.Purpose.STUDENT_FEEDBACK:
        from apps.feedback.models import StudentFeedback

        feedback = StudentFeedback.objects.select_related(
            "student", "class_record",
        ).filter(id=object_id).first()
        if feedback is None:
            raise NotFoundError(details={"resource": "student_feedback", "id": object_id})
        if company_id != feedback.company_id:
            raise ValidationError(details={"field": "company_id", "code": "object_company_mismatch"})
        if write:
            if actor.platform_role == UserAccount.PlatformRole.STUDENT and feedback.student.account_id == actor.id:
                return
            raise PermissionDenied()
        if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
            return
        if actor.company_id != feedback.company_id:
            raise PermissionDenied()
        if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
            return
        if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and feedback.student.home_store_id == actor.primary_store_id:
            return
        if actor.platform_role == UserAccount.PlatformRole.TRAINER and (
            feedback.class_record.trainer_id == actor.id or feedback.student.primary_trainer_id == actor.id
        ):
            return
        if actor.platform_role == UserAccount.PlatformRole.STUDENT and feedback.student.account_id == actor.id:
            return
        raise PermissionDenied()


@transaction.atomic
def _prepare_upload(
    *, actor, company, purpose, object_id, original_filename, content_type,
    file_size, thumbnail_content_type, thumbnail_file_size,
) -> tuple[MediaReference, tuple[MediaStorageOperation, MediaStorageOperation]]:
    item = MediaReference(
        company=company, uploaded_by=actor, purpose=purpose, object_id=object_id,
        original_filename=original_filename, content_type=content_type, file_size=file_size,
        thumbnail_content_type=thumbnail_content_type,
        thumbnail_file_size=thumbnail_file_size,
    )
    item.storage_key = f"media-references/{item.id.hex}"
    item.thumbnail_storage_key = f"media-thumbnails/{item.id.hex}"
    item.full_clean()
    item.save()
    operations = tuple(
        MediaStorageOperation.objects.create(
            operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
            state=MediaStorageOperation.State.PROCESSING,
            media_reference=item,
            storage_key=storage_key,
            next_attempt_at=timezone.now() + _UPLOAD_LEASE,
        )
        for storage_key in (item.storage_key, item.thumbnail_storage_key)
    )
    return item, operations


def upload_image_reference(
    *, actor_account_id: int, purpose: str, company_id: int | None,
    object_id: int | None, original_filename: str, content_type: str,
    file_size: int, stream, storage: FileStoragePort,
) -> MediaReference:
    actor = _actor(actor_account_id)
    _authorize_purpose(actor, purpose)
    company = _company(actor, company_id, purpose)
    if object_id is not None:
        raise ValidationError(
            details={"field": "object_id", "code": "binding_must_use_business_object"}
        )
    if content_type not in {"image/jpeg", "image/png", "image/webp"} or type(file_size) is not int or not 0 < file_size <= 10 * 1024 * 1024:
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    thumbnail, thumbnail_size, thumbnail_content_type = build_image_thumbnail(stream)
    item, operations = _prepare_upload(
        actor=actor, company=company, purpose=purpose, object_id=object_id,
        original_filename=original_filename, content_type=content_type, file_size=file_size,
        thumbnail_content_type=thumbnail_content_type,
        thumbnail_file_size=thumbnail_size,
    )
    try:
        storage.put(storage_key=item.storage_key, stream=stream, size=file_size, content_type=content_type)
        storage.put(
            storage_key=item.thumbnail_storage_key,
            stream=thumbnail,
            size=thumbnail_size,
            content_type=thumbnail_content_type,
        )
    except (StorageUnavailableError, ValueError) as error:
        with transaction.atomic():
            item = MediaReference.objects.select_for_update().get(id=item.id)
            item.state = MediaReference.State.UPLOAD_FAILED
            item.save(update_fields=["state", "updated_at"])
            MediaStorageOperation.objects.select_for_update().filter(
                id__in=[operation.id for operation in operations]
            ).update(
                state=MediaStorageOperation.State.PENDING,
                next_attempt_at=timezone.now(),
                attempts=1,
                last_error=(
                    "media_storage_unavailable"
                    if isinstance(error, StorageUnavailableError)
                    else "invalid_media_stream"
                ),
                updated_at=timezone.now(),
            )
        if isinstance(error, StorageUnavailableError):
            raise ServiceUnavailableError(
                code="media_storage_unavailable",
                message="媒体存储暂时不可用。",
            ) from None
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。") from None
    with transaction.atomic():
        item = MediaReference.objects.select_for_update().get(id=item.id)
        item.state = MediaReference.State.AVAILABLE
        item.save(update_fields=["state", "updated_at"])
        MediaStorageOperation.objects.filter(id__in=[operation.id for operation in operations]).delete()
    return item


def parse_reference(value: str) -> uuid.UUID:
    match = _REFERENCE.fullmatch(value or "")
    if not match:
        raise ValidationError(details={"field":"media_reference", "code":"invalid"})
    return uuid.UUID(hex=match.group(1))


@transaction.atomic
def discard_unbound_media(*, actor_account_id: int, reference: str) -> None:
    """Idempotently queue an uploader-owned, not-yet-bound image for deletion."""
    actor = _actor(actor_account_id)
    item = MediaReference.objects.select_for_update().filter(
        id=parse_reference(reference)
    ).first()
    if item is None:
        return
    if item.uploaded_by_id != actor.id:
        raise PermissionDenied()
    if item.object_id is not None:
        raise ConflictError(
            code="media_already_bound",
            message="已绑定媒体必须通过所属业务对象移除。",
        )
    if item.state == MediaReference.State.PENDING_DELETE:
        return
    if item.state != MediaReference.State.AVAILABLE:
        raise ConflictError(
            code="media_not_discardable",
            message="当前媒体状态不能执行此操作。",
        )
    item.state = MediaReference.State.PENDING_DELETE
    item.save(update_fields=["state", "updated_at"])
    for storage_key in (item.storage_key, item.thumbnail_storage_key):
        MediaStorageOperation.objects.get_or_create(
            operation_type=MediaStorageOperation.OperationType.DELETE,
            storage_key=storage_key,
            defaults={
                "media_reference": item,
                "state": MediaStorageOperation.State.PENDING,
            },
        )


@transaction.atomic
def replace_media_bindings(*, actor_account_id: int, company_id: int | None, purpose: str, object_id: int, references: list[str], max_count: int) -> list[str]:
    actor = _actor(actor_account_id)
    _authorize_purpose(actor, purpose)
    _authorize_object(actor, purpose, object_id, company_id, write=True)
    if not 0 <= len(references) <= max_count or len(set(references)) != len(references):
        raise ValidationError(details={"field":"media_reference", "code":"invalid_count_or_duplicate"})
    ids = [parse_reference(value) for value in references]
    items = list(MediaReference.objects.select_for_update().filter(id__in=ids).order_by("id"))
    if len(items) != len(ids):
        raise ValidationError(details={"field":"media_reference", "code":"not_found"})
    by_id = {item.id:item for item in items}
    ordered = [by_id[value] for value in ids]
    for item in ordered:
        if (
            item.purpose != purpose
            or item.company_id != company_id
            or item.state != MediaReference.State.AVAILABLE
            or item.object_id not in {None, object_id}
            or (item.object_id is None and item.uploaded_by_id != actor.id)
        ):
            raise PermissionDenied()
    desired = set(ids)
    removed = MediaReference.objects.select_for_update().filter(
        company_id=company_id, purpose=purpose, object_id=object_id,
        state=MediaReference.State.AVAILABLE,
    ).exclude(id__in=desired)
    for item in removed:
        item.state = MediaReference.State.PENDING_DELETE
        item.save(update_fields=["state", "updated_at"])
        for storage_key in (item.storage_key, item.thumbnail_storage_key):
            MediaStorageOperation.objects.get_or_create(
                operation_type=MediaStorageOperation.OperationType.DELETE,
                storage_key=storage_key,
                defaults={
                    "media_reference": item,
                    "state": MediaStorageOperation.State.PENDING,
                },
            )
    for index, item in enumerate(ordered):
        item.object_id = object_id
        item.sort_order = index
        item.save(update_fields=["object_id", "sort_order", "updated_at"])
    return [item.reference for item in ordered]


def get_temporary_access(
    *, actor_account_id: int, reference: str, storage: FileStoragePort,
    ttl_seconds: int, variant: str = "original",
):
    actor = _actor(actor_account_id)
    item = MediaReference.objects.filter(id=parse_reference(reference)).first()
    if item is None or item.state != MediaReference.State.AVAILABLE:
        raise NotFoundError(details={"resource":"media_reference"})
    if item.object_id is None:
        if item.uploaded_by_id != actor.id:
            raise PermissionDenied()
    else:
        _authorize_object(actor, item.purpose, item.object_id, item.company_id, write=False)
    if variant not in {"original", "thumbnail"}:
        raise ValidationError(details={"field": "variant", "code": "invalid_choice"})
    storage_key = item.storage_key if variant == "original" else item.thumbnail_storage_key
    return item, storage.temporary_get_url(
        storage_key=storage_key,
        ttl_seconds=ttl_seconds,
    )
