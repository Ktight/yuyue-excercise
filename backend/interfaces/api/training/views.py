import base64
import binascii
from datetime import datetime, timezone
import json
from urllib.parse import urlencode

from django.conf import settings
from django.core import signing
from rest_framework import exceptions
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework import status
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view
from interfaces.api.schema import authorization_contract, error_responses, id_parameter, pagination_parameters

from application.commands.training import (
    create_training_record,
    put_training_plan,
    reorder_training_record_media,
    delete_training_record_media,
    upload_training_record_media,
    update_training_record,
    validate_training_record_media_upload,
)
from application.errors import ApplicationError, ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.ports import TemporaryAccess
from infrastructure.storage.s3 import S3FileStorage
from application.queries.people import get_member
from application.queries.scheduling import get_course
from application.queries.training import (
    get_training_plan,
    get_training_record,
    get_training_record_for_course,
    get_training_record_for_course_member,
    get_training_record_media,
    list_training_plans,
    list_training_record_media,
    list_training_records,
)
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.errors import error_response

from .serializers import (
    MediaOrderSerializer,
    MediaUploadUnavailableSerializer,
    TrainingPlanPutSerializer,
    TrainingRecordCreateSerializer,
    TrainingRecordPatchSerializer,
    TrainingPlanEnvelopeSerializer, TrainingPlanListEnvelopeSerializer,
    TrainingRecordEnvelopeSerializer, TrainingRecordListEnvelopeSerializer,
    TrainingMediaEnvelopeSerializer, TrainingMediaListEnvelopeSerializer,
    TrainingMediaOrderEnvelopeSerializer,
    MediaKnownFailureEnvelopeSerializer, MediaTooLargeEnvelopeSerializer,
    serialize_training_plan,
    serialize_training_record,
    serialize_training_record_media,
)
from .media_upload import LimitedMediaUploadHandler, MediaFileTooLarge, clean_display_filename, detect_media_content

_PLAN_READ = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_current_members;member_self",
)
_PLAN_DETAIL = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_current_members;member_self",
    hides_parent=True,
)
_PLAN_WRITE = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_current_members;member_self",
    hides_parent=True, action="current_coach_only;owner_plus_coach_only_when_current_coach",
    state_conflicts=True,
)
_RECORD_READ = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_course_scope;member_course_scope",
)
_RECORD_DETAIL = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_course_scope;member_course_scope",
    hides_parent=True,
)
_RECORD_WRITE = authorization_contract(
    roles=("owner", "coach", "member"), scope="owner_all;coach_course_scope;member_course_scope",
    hides_parent=True, action="course_coach_only;owner_plus_coach_only_when_course_coach",
    state_conflicts=True,
)


_CURSOR_SALT = "interfaces.api.training.training-plan-cursor.v1"
_CURSOR_SIGNER = signing.Signer(
    key=settings.SECRET_KEY,
    salt=_CURSOR_SALT,
)
_RECORD_CURSOR_SIGNER = signing.Signer(
    key=settings.SECRET_KEY,
    salt="interfaces.api.training.training-record-cursor.v1",
)
_MEDIA_CURSOR_SIGNER = signing.Signer(
    key=settings.SECRET_KEY,
    salt="interfaces.api.training.training-record-media-cursor.v1",
)


def _invalid_parameter(*, field: str, code: str, message: str) -> ValidationError:
    return ValidationError(
        code="invalid_request",
        details={"fields": {field: [{"code": code, "message": message}]}},
    )


def _encode_cursor(item_id: int) -> str:
    payload = base64.urlsafe_b64encode(str(item_id).encode("ascii")).decode(
        "ascii"
    ).rstrip("=")
    return _CURSOR_SIGNER.sign(payload)


def _decode_cursor(cursor: str) -> int:
    try:
        payload = _CURSOR_SIGNER.unsign(cursor)
        padded = payload + "=" * (-len(payload) % 4)
        decoded = base64.b64decode(
            padded.encode("ascii"),
            altchars=b"-_",
            validate=True,
        ).decode("ascii")
        item_id = int(decoded)
    except (
        signing.BadSignature,
        UnicodeEncodeError,
        UnicodeDecodeError,
        ValueError,
        binascii.Error,
    ):
        raise _invalid_parameter(
            field="cursor",
            code="invalid_cursor",
            message="游标无效。",
        ) from None
    if (
        type(item_id) is not int
        or item_id <= 0
        or _encode_cursor(item_id) != cursor
    ):
        raise _invalid_parameter(
            field="cursor",
            code="invalid_cursor",
            message="游标无效。",
        )
    return item_id


def _pagination_parameters(request) -> tuple[int, int | None]:
    allowed = {"page_size", "cursor"}
    unknown = set(request.query_params) - allowed
    if unknown:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [{"code": "unknown_field", "message": "未知参数。"}]
                    for field in sorted(unknown)
                }
            },
        )
    for field in allowed:
        if len(request.query_params.getlist(field)) > 1:
            raise _invalid_parameter(
                field=field,
                code="multiple_values",
                message="参数只能提供一次。",
            )
    raw_page_size = request.query_params.get("page_size", "50")
    try:
        page_size = int(raw_page_size)
    except (TypeError, ValueError):
        raise _invalid_parameter(
            field="page_size",
            code="invalid_integer",
            message="分页大小必须是整数。",
        ) from None
    if not 1 <= page_size <= 100:
        raise _invalid_parameter(
            field="page_size",
            code="out_of_range",
            message="分页大小必须在 1 到 100 之间。",
        )
    raw_cursor = request.query_params.get("cursor")
    return page_size, _decode_cursor(raw_cursor) if raw_cursor is not None else None


def _list_response(*, request, plans) -> Response:
    page_size, after_id = _pagination_parameters(request)
    remaining = (
        tuple(plan for plan in plans if plan.id > after_id)
        if after_id is not None
        else plans
    )
    page = remaining[:page_size]
    next_link = None
    if len(remaining) > page_size:
        query = urlencode(
            {
                "page_size": page_size,
                "cursor": _encode_cursor(page[-1].id),
            }
        )
        next_link = f"{request.path}?{query}"
    return Response(
        {
            "data": [serialize_training_plan(plan) for plan in page],
            "meta": {"page_size": page_size},
            "links": {"next": next_link},
        }
    )


def _reject_query_params(request) -> None:
    if request.query_params:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [{"code": "unknown_field", "message": "未知参数。"}]
                    for field in sorted(request.query_params)
                }
            },
        )


def _reject_duplicate_form_fields(request) -> None:
    unknown = [field for field in request.data if field != "file"]
    if unknown:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [{"code": "unknown_field", "message": "Unknown field."}]
                    for field in sorted(unknown)
                }
            },
        )
    duplicate = [
        field
        for field in request.data
        if hasattr(request.data, "getlist") and len(request.data.getlist(field)) > 1
    ]
    if duplicate:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [
                        {
                            "code": "multiple_values",
                            "message": "Field may only be provided once.",
                        }
                    ]
                    for field in sorted(duplicate)
                }
            },
        )


def _utc_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _signed_json(signer, data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")
    return signer.sign(base64.urlsafe_b64encode(raw).decode("ascii").rstrip("="))


def _unsigned_json(signer, token: str, fields: set[str]) -> dict:
    try:
        payload = signer.unsign(token)
        raw = base64.b64decode(
            (payload + "=" * (-len(payload) % 4)).encode("ascii"),
            altchars=b"-_",
            validate=True,
        )
        data = json.loads(raw.decode("ascii"))
    except (signing.BadSignature, binascii.Error, UnicodeError, ValueError, TypeError, json.JSONDecodeError):
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。") from None
    if not isinstance(data, dict) or set(data) != fields or _signed_json(signer, data) != token:
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。")
    return data


def _record_cursor(record) -> str:
    return _signed_json(_RECORD_CURSOR_SIGNER, {"id": record.id, "starts_at": _utc_z(record.starts_at)})


def _decode_record_cursor(token: str):
    data = _unsigned_json(_RECORD_CURSOR_SIGNER, token, {"id", "starts_at"})
    try:
        item_id = data["id"]
        starts_at = datetime.fromisoformat(data["starts_at"].replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。") from None
    if (
        type(item_id) is not int
        or item_id < 1
        or starts_at.tzinfo is None
        or _utc_z(starts_at) != data["starts_at"]
    ):
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。")
    return starts_at, item_id


def _media_cursor(item) -> str:
    return _signed_json(_MEDIA_CURSOR_SIGNER, {
        "id": item.id, "sort_order": item.sort_order, "uploaded_at": _utc_z(item.uploaded_at),
    })


def _decode_media_cursor(token: str):
    data = _unsigned_json(_MEDIA_CURSOR_SIGNER, token, {"id", "sort_order", "uploaded_at"})
    try:
        item_id, sort_order = data["id"], data["sort_order"]
        uploaded_at = datetime.fromisoformat(data["uploaded_at"].replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError):
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。") from None
    if (
        type(item_id) is not int
        or item_id < 1
        or type(sort_order) is not int
        or sort_order < 0
        or uploaded_at.tzinfo is None
        or _utc_z(uploaded_at) != data["uploaded_at"]
    ):
        raise _invalid_parameter(field="cursor", code="invalid_cursor", message="游标无效。")
    return sort_order, uploaded_at, item_id


def _strict_page(request, decoder):
    allowed = {"page_size", "cursor"}
    unknown = set(request.query_params) - allowed
    if unknown:
        raise ValidationError(code="invalid_request", details={"fields": {
            field: [{"code": "unknown_field", "message": "未知参数。"}] for field in sorted(unknown)}})
    for field in allowed:
        if len(request.query_params.getlist(field)) > 1:
            raise _invalid_parameter(field=field, code="multiple_values", message="参数只能提供一次。")
    raw = request.query_params.get("page_size", "50")
    if not raw.isascii() or not raw.isdecimal() or str(int(raw)) != raw:
        raise _invalid_parameter(field="page_size", code="invalid_integer", message="分页大小必须是 canonical 整数。")
    size = int(raw)
    if not 1 <= size <= 100:
        raise _invalid_parameter(field="page_size", code="out_of_range", message="分页大小必须在 1 到 100 之间。")
    token = request.query_params.get("cursor")
    return size, decoder(token) if token is not None else None


def _page_response(request, items, *, decoder, encoder, position, serializer):
    size, after = _strict_page(request, decoder)
    remaining = tuple(item for item in items if after is None or position(item, after))
    page = remaining[:size]
    next_link = None
    if len(remaining) > size:
        next_link = f"{request.path}?{urlencode({'page_size': size, 'cursor': encoder(page[-1])})}"
    return Response({"data": [serializer(item) for item in page],
                     "meta": {"page_size": size}, "links": {"next": next_link}})


class TrainingAPIView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        if isinstance(exc, MediaFileTooLarge):
            return error_response(request=self.request, code=exc.code, message=exc.message, details=exc.details, status_code=413)
        if isinstance(exc, ApplicationError) and exc.code in {"media_storage_unavailable", "media_persistence_unavailable"}:
            return error_response(request=self.request, code=exc.code, message=exc.message, details=exc.details, status_code=503)
        return super().handle_exception(exc)


def _storage():
    try:
        return S3FileStorage(settings.MEDIA_STORAGE)
    except ValueError:
        raise ConflictError(code="media_storage_unavailable", message="媒体存储暂不可用。") from None


class _LazyMediaQueryStorage:
    """Construct the configured adapter only when visible media needs signing."""

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        return _storage().temporary_get_url(
            storage_key=storage_key,
            ttl_seconds=ttl_seconds,
        )


class _LazyMediaDeleteStorage:
    """Construct the configured adapter only after command preflight succeeds."""

    def delete(self, *, storage_key):
        return _storage().delete(storage_key=storage_key)


class _ScopeOnlyMediaStorage:
    """Satisfy the read DTO without touching external storage during scope checks."""

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        return TemporaryAccess(
            access_url="https://scope.invalid/media",
            expires_at=timezone_now(),
        )


def _media_query_args():
    return {
        "storage": _LazyMediaQueryStorage(),
        "url_ttl_seconds": settings.MEDIA_STORAGE.get_url_ttl_seconds,
    }


def _validate_media_upload_scope(*, actor_account_id: int, record_id: int) -> None:
    """Run the public write preflight while preserving hidden-resource semantics."""
    try:
        validate_training_record_media_upload(
            actor_account_id=actor_account_id,
            record_id=record_id,
        )
    except PermissionDenied as permission_error:
        try:
            get_training_record(
                actor_account_id=actor_account_id,
                record_id=record_id,
                now=timezone_now(),
                storage=_ScopeOnlyMediaStorage(),
                url_ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
            )
        except NotFoundError:
            raise
        except ApplicationError:
            # A visible record remains forbidden even if an existing media URL
            # cannot currently be signed.
            pass
        raise permission_error


class StrictJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        encoding = (parser_context or {}).get("encoding") or settings.DEFAULT_CHARSET

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON object key")
                result[key] = value
            return result

        def reject_constant(value):
            raise ValueError(f"invalid JSON constant: {value}")

        try:
            return json.loads(
                stream.read().decode(encoding),
                object_pairs_hook=unique_object,
                parse_constant=reject_constant,
            )
        except (UnicodeError, ValueError, TypeError) as error:
            raise exceptions.ParseError("Malformed or non-canonical JSON request.") from error


class TrainingJSONAPIView(TrainingAPIView):
    parser_classes = [StrictJSONParser]


@extend_schema_view(get=extend_schema(operation_id="training_plans_list", parameters=pagination_parameters(default_page_size=50), responses={200: TrainingPlanListEnvelopeSerializer, **error_responses(400, 401, 500)}, extensions=_PLAN_READ))
class TrainingPlanListView(TrainingAPIView):
    def get(self, request):
        plans = list_training_plans(actor_account_id=request.user.id)
        return _list_response(request=request, plans=plans)


@extend_schema_view(
    get=extend_schema(operation_id="member_training_plan_retrieve", parameters=[id_parameter("member_id")], responses={200: TrainingPlanEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_PLAN_DETAIL),
    put=extend_schema(operation_id="member_training_plan_update", parameters=[id_parameter("member_id")], request=TrainingPlanPutSerializer, responses={200: TrainingPlanEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_PLAN_WRITE),
)
class MemberTrainingPlanView(TrainingAPIView):
    def get(self, request, member_id: int):
        plan = get_training_plan(
            actor_account_id=request.user.id,
            member_id=member_id,
        )
        _reject_query_params(request)
        return Response({"data": serialize_training_plan(plan)})

    def put(self, request, member_id: int):
        try:
            get_training_plan(
                actor_account_id=request.user.id,
                member_id=member_id,
            )
        except NotFoundError:
            get_member(
                actor_account_id=request.user.id,
                member_id=member_id,
            )
        _reject_query_params(request)
        data = self.validate(TrainingPlanPutSerializer(data=request.data))
        put_training_plan(
            actor_account_id=request.user.id,
            member_id=member_id,
            content=data["content"],
        )
        plan = get_training_plan(
            actor_account_id=request.user.id,
            member_id=member_id,
        )
        return Response({"data": serialize_training_plan(plan)})


@extend_schema_view(get=extend_schema(operation_id="training_records_list", parameters=pagination_parameters(default_page_size=50), responses={200: TrainingRecordListEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 500)}, extensions=_RECORD_READ))
class TrainingRecordListView(TrainingJSONAPIView):
    def get(self, request):
        records = list_training_records(actor_account_id=request.user.id, now=timezone_now(), **_media_query_args())
        return _page_response(
            request, records, decoder=_decode_record_cursor, encoder=_record_cursor,
            position=lambda item, after: (item.starts_at, item.id) < after,
            serializer=serialize_training_record,
        )


@extend_schema_view(
    get=extend_schema(operation_id="training_records_retrieve", parameters=[id_parameter("record_id")], responses={200: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_RECORD_DETAIL),
    patch=extend_schema(operation_id="training_records_update", parameters=[id_parameter("record_id")], request=TrainingRecordPatchSerializer, responses={200: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_RECORD_WRITE),
)
class TrainingRecordDetailView(TrainingJSONAPIView):
    def get(self, request, record_id: int):
        record = get_training_record(actor_account_id=request.user.id, record_id=int(record_id), now=timezone_now(), **_media_query_args())
        _reject_query_params(request)
        return Response({"data": serialize_training_record(record)})

    def patch(self, request, record_id: int):
        record_id = int(record_id)
        get_training_record(actor_account_id=request.user.id, record_id=record_id, now=timezone_now(), **_media_query_args())
        _reject_query_params(request)
        data = self.validate(TrainingRecordPatchSerializer(data=request.data))
        update_training_record(actor_account_id=request.user.id, record_id=record_id, **data)
        record = get_training_record(actor_account_id=request.user.id, record_id=record_id, now=timezone_now(), **_media_query_args())
        return Response({"data": serialize_training_record(record)})


@extend_schema_view(
    get=extend_schema(operation_id="course_training_record_retrieve", parameters=[id_parameter("course_id")], responses={200: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_RECORD_DETAIL),
    post=extend_schema(operation_id="course_training_record_create", parameters=[id_parameter("course_id")], request=TrainingRecordCreateSerializer, responses={201: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_RECORD_WRITE),
)
class CourseTrainingRecordView(TrainingJSONAPIView):
    def get(self, request, course_id: int):
        course_id = int(course_id)
        record = get_training_record_for_course(
            actor_account_id=request.user.id,
            course_id=course_id,
            now=timezone_now(), **_media_query_args(),
        )
        _reject_query_params(request)
        return Response({"data": serialize_training_record(record)})

    def post(self, request, course_id: int):
        course_id = int(course_id)
        get_course(actor_account_id=request.user.id, course_id=course_id, now=timezone_now())
        _reject_query_params(request)
        data = self.validate(TrainingRecordCreateSerializer(data=request.data))
        record = create_training_record(actor_account_id=request.user.id, course_id=course_id, **data)
        view = get_training_record(actor_account_id=request.user.id, record_id=record.id, now=timezone_now(), **_media_query_args())
        return Response({"data": serialize_training_record(view)}, status=status.HTTP_201_CREATED)


@extend_schema_view(
    get=extend_schema(operation_id="course_member_training_record_retrieve", parameters=[id_parameter("course_id"), id_parameter("member_id")], responses={200: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_RECORD_DETAIL),
    post=extend_schema(operation_id="course_member_training_record_create", parameters=[id_parameter("course_id"), id_parameter("member_id")], request=TrainingRecordCreateSerializer, responses={201: TrainingRecordEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_RECORD_WRITE),
)
class CourseMemberTrainingRecordView(TrainingJSONAPIView):
    def get(self, request, course_id: int, member_id: int):
        course_id = int(course_id)
        member_id = int(member_id)
        get_course(
            actor_account_id=request.user.id,
            course_id=course_id,
            now=timezone_now(),
        )
        record = get_training_record_for_course_member(
            actor_account_id=request.user.id,
            course_id=course_id,
            target_member_id=member_id,
            now=timezone_now(),
            **_media_query_args(),
        )
        _reject_query_params(request)
        return Response({"data": serialize_training_record(record)})

    def post(self, request, course_id: int, member_id: int):
        course_id = int(course_id)
        member_id = int(member_id)
        get_course(
            actor_account_id=request.user.id,
            course_id=course_id,
            now=timezone_now(),
        )
        _reject_query_params(request)
        data = self.validate(TrainingRecordCreateSerializer(data=request.data))
        record = create_training_record(
            actor_account_id=request.user.id,
            course_id=course_id,
            member_id=member_id,
            **data,
        )
        view = get_training_record(
            actor_account_id=request.user.id,
            record_id=record.id,
            now=timezone_now(),
            **_media_query_args(),
        )
        return Response(
            {"data": serialize_training_record(view)},
            status=status.HTTP_201_CREATED,
        )


@extend_schema_view(
    get=extend_schema(operation_id="training_record_media_list", parameters=[id_parameter("record_id"), *pagination_parameters(default_page_size=50)], responses={200: TrainingMediaListEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_RECORD_DETAIL),
    post=extend_schema(operation_id="training_record_media_create", parameters=[id_parameter("record_id")], request={"multipart/form-data": MediaUploadUnavailableSerializer}, responses={201: TrainingMediaEnvelopeSerializer, 413: MediaTooLargeEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_RECORD_WRITE),
)
class TrainingRecordMediaListView(TrainingAPIView):
    parser_classes = [MultiPartParser]

    def initialize_request(self, request, *args, **kwargs):
        request.upload_handlers.insert(0, LimitedMediaUploadHandler(
            request, max_bytes=settings.MEDIA_STORAGE.max_file_bytes
        ))
        return super().initialize_request(request, *args, **kwargs)

    def get(self, request, record_id: int):
        record_id = int(record_id)
        items = list_training_record_media(actor_account_id=request.user.id, record_id=record_id, now=timezone_now(), **_media_query_args())
        return _page_response(
            request, items, decoder=_decode_media_cursor, encoder=_media_cursor,
            position=lambda item, after: (item.sort_order, item.uploaded_at, item.id) > after,
            serializer=serialize_training_record_media,
        )

    def post(self, request, record_id: int):
        record_id = int(record_id)
        _validate_media_upload_scope(
            actor_account_id=request.user.id,
            record_id=record_id,
        )
        _reject_query_params(request)
        _reject_duplicate_form_fields(request)
        candidate = request.data.get("file")
        if candidate is not None and getattr(candidate, "size", None) == 0:
            raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
        data = self.validate(MediaUploadUnavailableSerializer(data=request.data))
        upload = data["file"]
        _, content_type = detect_media_content(
            upload, allowed_mime_types=settings.MEDIA_STORAGE.allowed_mime_types
        )
        storage = _storage()
        media = upload_training_record_media(
            actor_account_id=request.user.id, record_id=record_id, stream=upload,
            file_size=upload.size, content_type=content_type,
            original_filename=clean_display_filename(upload.name), storage=storage,
        )
        item = get_training_record_media(
            actor_account_id=request.user.id, record_id=record_id, media_id=media.id,
            now=timezone_now(), storage=storage,
            url_ttl_seconds=settings.MEDIA_STORAGE.get_url_ttl_seconds,
        )
        return Response({"data": serialize_training_record_media(item)}, status=201)


@extend_schema_view(put=extend_schema(operation_id="training_record_media_order_update", parameters=[id_parameter("record_id")], request=MediaOrderSerializer, responses={200: TrainingMediaOrderEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)}, extensions=_RECORD_WRITE))
class TrainingRecordMediaOrderView(TrainingJSONAPIView):
    def put(self, request, record_id: int):
        record_id = int(record_id)
        _validate_media_upload_scope(
            actor_account_id=request.user.id,
            record_id=record_id,
        )
        _reject_query_params(request)
        data = self.validate(MediaOrderSerializer(data=request.data))
        reorder_training_record_media(
            actor_account_id=request.user.id,
            record_id=record_id,
            media_ids=data["media_ids"],
        )
        items = list_training_record_media(actor_account_id=request.user.id, record_id=record_id, now=timezone_now(), **_media_query_args())
        return Response({"data": [serialize_training_record_media(item) for item in items]})


@extend_schema_view(
    get=extend_schema(operation_id="training_record_media_retrieve", parameters=[id_parameter("record_id"), id_parameter("media_id")], responses={200: TrainingMediaEnvelopeSerializer, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 404, 500)}, extensions=_RECORD_DETAIL),
    delete=extend_schema(operation_id="training_record_media_destroy", parameters=[id_parameter("record_id"), id_parameter("media_id")], request=None, responses={204: None, 503: MediaKnownFailureEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 500)}, extensions=_RECORD_WRITE),
)
class TrainingRecordMediaDetailView(TrainingJSONAPIView):
    def get(self, request, record_id: int, media_id: int):
        item = get_training_record_media(
            actor_account_id=request.user.id, record_id=int(record_id),
            media_id=int(media_id), now=timezone_now(), **_media_query_args(),
        )
        _reject_query_params(request)
        return Response({"data": serialize_training_record_media(item)})

    def delete(self, request, record_id: int, media_id: int):
        record_id, media_id = int(record_id), int(media_id)
        _validate_media_upload_scope(
            actor_account_id=request.user.id,
            record_id=record_id,
        )
        _reject_query_params(request)
        delete_training_record_media(
            actor_account_id=request.user.id, record_id=record_id,
            media_id=media_id, storage=_LazyMediaDeleteStorage(),
        )
        return Response(status=204)


def timezone_now():
    from django.utils import timezone as django_timezone
    return django_timezone.now()
