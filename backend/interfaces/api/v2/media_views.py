"""V2 private image upload and short-lived authorized access endpoints."""

from django.conf import settings
from django.core import signing
from django.http import FileResponse
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.errors import ServiceUnavailableError, ValidationError
from application.media_references import (
    discard_unbound_media,
    get_temporary_access,
    upload_image_reference,
)
from application.queries.v2_media import available_media_for_storage_key
from infrastructure.storage import LocalFileStorage, S3FileStorage
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.training.media_upload import (
    LimitedMediaUploadHandler,
    MediaFileTooLarge,
    clean_display_filename,
    detect_media_content,
)
from interfaces.api.errors import error_response

from .authentication import TenantJWTAuthentication
from .media_serializers import V2MediaAccessSerializer, V2MediaUploadSerializer


_IMAGE_MIME_TYPES = ("image/jpeg", "image/png", "image/webp")
_MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _local_storage() -> LocalFileStorage:
    return LocalFileStorage(
        settings.BASE_DIR / ".private-media",
        max_file_bytes=_MAX_IMAGE_BYTES,
        max_ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
    )


def _storage():
    if settings.MEDIA_STORAGE.enabled:
        return S3FileStorage(settings.MEDIA_STORAGE)
    if settings.DEBUG:
        return _local_storage()
    raise ServiceUnavailableError(
        code="media_storage_unavailable",
        message="媒体存储尚未配置。",
    )


def _serialized_access(*, actor_id: int, reference: str, storage) -> dict:
    item, original = get_temporary_access(
        actor_account_id=actor_id,
        reference=reference,
        storage=storage,
        ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
        variant="original",
    )
    _, thumbnail = get_temporary_access(
        actor_account_id=actor_id,
        reference=reference,
        storage=storage,
        ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
        variant="thumbnail",
    )
    return {
        "reference": item.reference,
        "purpose": item.purpose,
        "state": item.state,
        "object_id": item.object_id,
        "content_type": item.content_type,
        "file_size": item.file_size,
        "access_url": original.access_url,
        "thumbnail_access_url": thumbnail.access_url,
        "expires_at": min(original.expires_at, thumbnail.expires_at),
    }


class V2MediaCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def initialize_request(self, request, *args, **kwargs):
        request.upload_handlers.insert(
            0,
            LimitedMediaUploadHandler(request, max_bytes=_MAX_IMAGE_BYTES),
        )
        return super().initialize_request(request, *args, **kwargs)

    def handle_exception(self, exc):
        if isinstance(exc, MediaFileTooLarge):
            return error_response(
                request=self.request,
                code=exc.code,
                message=exc.message,
                details=exc.details,
                status_code=413,
            )
        return super().handle_exception(exc)

    @extend_schema(
        operation_id="v2_media_image_create",
        request=V2MediaUploadSerializer,
        responses={201: V2MediaAccessSerializer},
    )
    def post(self, request):
        for field in ("file", "purpose", "company_id"):
            if len(request.data.getlist(field)) > 1:
                raise ValidationError(
                    details={"field": field, "code": "multiple_values"}
                )
        data = self.validate(V2MediaUploadSerializer(data=request.data))
        upload = data.pop("file")
        _, content_type = detect_media_content(
            upload,
            allowed_mime_types=tuple(
                value
                for value in _IMAGE_MIME_TYPES
                if value in settings.MEDIA_STORAGE.allowed_mime_types
            ),
        )
        storage = _storage()
        item = upload_image_reference(
            actor_account_id=request.user.id,
            purpose=data["purpose"],
            company_id=data.get("company_id"),
            object_id=None,
            original_filename=clean_display_filename(upload.name),
            content_type=content_type,
            file_size=upload.size,
            stream=upload,
            storage=storage,
        )
        return Response(
            _serialized_access(
                actor_id=request.user.id,
                reference=item.reference,
                storage=storage,
            ),
            status=201,
        )

    @extend_schema(
        operation_id="v2_media_image_discard",
        parameters=[OpenApiParameter("reference", str, required=True)],
        request=None,
        responses={204: None},
    )
    def delete(self, request):
        if set(request.query_params) != {"reference"} or len(
            request.query_params.getlist("reference")
        ) != 1:
            raise ValidationError(
                details={"field": "reference", "code": "required_or_duplicate"}
            )
        discard_unbound_media(
            actor_account_id=request.user.id,
            reference=request.query_params["reference"],
        )
        return Response(status=204)


class V2MediaAccessView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_media_access_retrieve",
        parameters=[OpenApiParameter("reference", str, required=True)],
        responses={200: V2MediaAccessSerializer},
    )
    def get(self, request):
        if set(request.query_params) != {"reference"} or len(
            request.query_params.getlist("reference")
        ) != 1:
            raise ValidationError(
                details={"field": "reference", "code": "required_or_duplicate"}
            )
        return Response(
            _serialized_access(
                actor_id=request.user.id,
                reference=request.query_params["reference"],
                storage=_storage(),
            )
        )


class V2LocalMediaContentView(ApplicationAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="v2_local_media_content_retrieve",
        parameters=[OpenApiParameter("token", str, required=True)],
        responses={(200, "image/jpeg"): bytes, (200, "image/png"): bytes, (200, "image/webp"): bytes},
        auth=[],
    )
    def get(self, request):
        if settings.MEDIA_STORAGE.enabled or not settings.DEBUG:
            raise NotFound()
        token = request.query_params.get("token", "")
        try:
            payload = signing.loads(
                token,
                salt="newyoga.private-media.v1",
                max_age=settings.MEDIA_STORAGE.get_url_ttl_seconds,
            )
        except signing.BadSignature:
            raise NotFound() from None
        storage_key = payload.get("storage_key") if isinstance(payload, dict) else None
        item, class_media = available_media_for_storage_key(storage_key)
        if item is None and class_media is None:
            raise NotFound()
        is_thumbnail = storage_key == (item.thumbnail_storage_key if item is not None else class_media.thumbnail_storage_key)
        content_type = (
            (item.thumbnail_content_type if is_thumbnail else item.content_type)
            if item is not None else ("image/jpeg" if is_thumbnail else class_media.content_type)
        )
        content_length = (
            (item.thumbnail_file_size if is_thumbnail else item.file_size)
            if item is not None else class_media.file_size
        )
        response = FileResponse(
            _local_storage().open(storage_key),
            content_type=content_type,
        )
        if not is_thumbnail or item is not None:
            response["Content-Length"] = content_length
        response["Cache-Control"] = "private, no-store"
        response["Content-Disposition"] = "inline"
        response["X-Content-Type-Options"] = "nosniff"
        return response
