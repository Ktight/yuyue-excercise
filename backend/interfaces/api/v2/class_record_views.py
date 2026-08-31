from django.conf import settings
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.v2_class_records import (
    batch_create_class_records, create_class_record, create_class_template,
    delete_class_template, unlink_class_record_plan, update_class_record, update_class_template,
)
from application.queries.v2_training_plans import calculate_plan_progress_batch
from application.queries.v2_class_records import (
    available_class_media,
    class_record_queryset,
    visible_class_records,
    visible_class_templates,
)
from application.class_media import (
    delete_class_media, signed_class_media, update_class_media, upload_class_media,
)
from application.errors import ValidationError
from apps.training.models import ClassRecord, ClassTemplate
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.errors import error_response
from interfaces.api.schema import error_responses
from interfaces.api.training.media_upload import (
    LimitedMediaUploadHandler, MediaFileTooLarge, clean_display_filename,
    detect_media_content,
)

from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER
from .class_record_serializers import (
    BatchClassRecordSerializer, ClassMediaSerializer, ClassMediaUpdateSerializer,
    ClassMediaUploadSerializer, ClassRecordListSerializer, ClassRecordSerializer,
    ClassRecordUpdateSerializer, ClassRecordWriteSerializer,
    ClassTemplateListSerializer, ClassTemplateSerializer, ClassTemplateUpdateSerializer,
    ClassTemplateWriteSerializer, serialize_class_record, serialize_class_template,
)
from .media_views import _storage


ERRORS = error_responses(400, 401, 403, 404, 409, 500)


def _query_value(request, name: str):
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError(details={"field": name, "code": "multiple_values"})
    return values[0] if values else None


def _positive_id_query(request, name: str):
    value = _query_value(request, name)
    if value is None:
        return None
    if not value.isascii() or not value.isdecimal() or int(value) < 1:
        raise ValidationError(details={"field": name, "code": "invalid_integer"})
    return int(value)


def _serialize_records(records):
    items = list(records)
    plans = {
        item.plan_id: item.plan
        for item in items
        if item.plan_id is not None
    }
    progress = calculate_plan_progress_batch(plans.values())
    return [
        serialize_class_record(
            item,
            plan_progress=progress.get(item.plan_id),
        )
        for item in items
    ]


class V2ClassRecordCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_class_records_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("student_id", int), OpenApiParameter("schedule_id", int),
            OpenApiParameter("trainer_id", int), OpenApiParameter("status", str),
            OpenApiParameter("date_from", str), OpenApiParameter("date_to", str),
            OpenApiParameter("ordering", str, enum=["class_date", "-class_date"]),
        ],
        responses={200: ClassRecordListSerializer, **ERRORS},
    )
    def get(self, request):
        allowed = {"student_id", "schedule_id", "trainer_id", "status", "date_from", "date_to", "ordering", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        queryset = visible_class_records(request.user)
        for name in ("student_id", "schedule_id", "trainer_id"):
            value = _positive_id_query(request, name)
            if value is not None:
                queryset = queryset.filter(**{name: value})
        status_value = _query_value(request, "status")
        if status_value is not None:
            if status_value not in ClassRecord.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status_value)
        for name, lookup in (("date_from", "class_date__gte"), ("date_to", "class_date__lte")):
            value = _query_value(request, name)
            if value is not None:
                parsed = parse_date(value)
                if parsed is None:
                    raise ValidationError(details={"field": name, "code": "invalid_date"})
                queryset = queryset.filter(**{lookup: parsed})
        ordering = _query_value(request, "ordering") or "-class_date"
        if ordering not in ["class_date", "-class_date"]:
            raise ValidationError(details={"field": "ordering", "code": "invalid_choice"})
        paginator, page = self.paginate(request, queryset.order_by(ordering, "-id"))
        return paginator.get_paginated_response(_serialize_records(page))

    @extend_schema(
        operation_id="v2_class_records_create", request=ClassRecordWriteSerializer,
        responses={201: ClassRecordSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(ClassRecordWriteSerializer(data=request.data))
        attendance_id = data.pop("attendance_id")
        record = create_class_record(actor_account_id=request.user.id, attendance_id=attendance_id, data=data)
        return Response(serialize_class_record(class_record_queryset().get(id=record.id)), status=201)


class V2ClassRecordDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, record_id):
        item = visible_class_records(request.user).filter(id=record_id).first()
        if item is None:
            raise NotFound()
        return item

    @extend_schema(operation_id="v2_class_records_retrieve", responses={200: ClassRecordSerializer, **ERRORS})
    def get(self, request, record_id: int):
        return Response(serialize_class_record(self._get(request, record_id)))

    @extend_schema(
        operation_id="v2_class_records_update", request=ClassRecordUpdateSerializer,
        responses={200: ClassRecordSerializer, **ERRORS},
    )
    def patch(self, request, record_id: int):
        self._get(request, record_id)
        data = self.validate(ClassRecordUpdateSerializer(data=request.data, partial=True))
        record = update_class_record(actor_account_id=request.user.id, record_id=record_id, values=data)
        return Response(serialize_class_record(class_record_queryset().get(id=record.id)))


class V2ClassRecordUnlinkPlanView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_class_records_unlink_plan",
        request=None,
        responses={200: ClassRecordSerializer, **ERRORS},
    )
    def post(self, request, record_id: int):
        if request.data:
            raise ValidationError(details={"field": "request", "code": "must_be_empty"})
        item = visible_class_records(request.user).filter(id=record_id).first()
        if item is None:
            raise NotFound()
        record = unlink_class_record_plan(actor_account_id=request.user.id, record_id=record_id)
        return Response(serialize_class_record(class_record_queryset().get(id=record.id)))


class V2BatchClassRecordView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_class_records_batch_create", request=BatchClassRecordSerializer,
        responses={201: ClassRecordListSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(BatchClassRecordSerializer(data=request.data))
        records = batch_create_class_records(actor_account_id=request.user.id, **data)
        hydrated = class_record_queryset().filter(id__in=[item.id for item in records]).order_by("id")
        return Response({"results": _serialize_records(hydrated)}, status=201)


class V2ClassTemplateCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_class_templates_list",
        parameters=[PAGE_PARAMETER, OpenApiParameter("scope", str), OpenApiParameter("status", str), OpenApiParameter("course_template_id", int)],
        responses={200: ClassTemplateListSerializer, **ERRORS},
    )
    def get(self, request):
        allowed = {"scope", "status", "course_template_id", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        queryset = visible_class_templates(request.user)
        scope_value = _query_value(request, "scope")
        if scope_value is not None:
            if scope_value not in ClassTemplate.Scope.values:
                raise ValidationError(details={"field": "scope", "code": "invalid_choice"})
            queryset = queryset.filter(scope=scope_value)
        status_value = _query_value(request, "status")
        if status_value is not None:
            if status_value not in ClassTemplate.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status_value)
        course_template_id = _positive_id_query(request, "course_template_id")
        if course_template_id is not None:
            queryset = queryset.filter(course_template_id=course_template_id)
        return self.paginated_response(
            request,
            queryset.order_by("scope", "name", "id"),
            serialize_class_template,
        )

    @extend_schema(
        operation_id="v2_class_templates_create", request=ClassTemplateWriteSerializer,
        responses={201: ClassTemplateSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(ClassTemplateWriteSerializer(data=request.data))
        template = create_class_template(actor_account_id=request.user.id, **data)
        return Response(serialize_class_template(visible_class_templates(request.user).get(id=template.id)), status=201)


class V2ClassTemplateDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, template_id):
        item = visible_class_templates(request.user).filter(id=template_id).first()
        if item is None:
            raise NotFound()
        return item

    @extend_schema(operation_id="v2_class_templates_retrieve", responses={200: ClassTemplateSerializer, **ERRORS})
    def get(self, request, template_id: int):
        return Response(serialize_class_template(self._get(request, template_id)))

    @extend_schema(
        operation_id="v2_class_templates_update", request=ClassTemplateUpdateSerializer,
        responses={200: ClassTemplateSerializer, **ERRORS},
    )
    def patch(self, request, template_id: int):
        self._get(request, template_id)
        data = self.validate(ClassTemplateUpdateSerializer(data=request.data, partial=True))
        template = update_class_template(actor_account_id=request.user.id, template_id=template_id, values=data)
        return Response(serialize_class_template(visible_class_templates(request.user).get(id=template.id)))

    @extend_schema(operation_id="v2_class_templates_destroy", request=None, responses={204: None, **ERRORS})
    def delete(self, request, template_id: int):
        self._get(request, template_id)
        delete_class_template(actor_account_id=request.user.id, template_id=template_id)
        return Response(status=204)


def _serialized_signed_media(*, actor_id, record_id, item, storage):
    data = {
        "id": str(item.id), "media_type": item.media_type,
        "original_filename": item.original_filename, "file_size": item.file_size,
        "caption": item.caption, "annotations": item.annotations,
        "sort_order": item.sort_order, "storage_state": item.storage_state,
    }
    data.update(signed_class_media(
        actor_account_id=actor_id, record_id=record_id, media_id=item.id, storage=storage,
    ))
    return data


class V2ClassMediaCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def initialize_request(self, request, *args, **kwargs):
        request.upload_handlers.insert(0, LimitedMediaUploadHandler(request, max_bytes=10 * 1024 * 1024))
        return super().initialize_request(request, *args, **kwargs)

    def handle_exception(self, exc):
        if isinstance(exc, MediaFileTooLarge):
            return error_response(
                request=self.request, code=exc.code, message=exc.message,
                details=exc.details, status_code=413,
            )
        return super().handle_exception(exc)

    @extend_schema(operation_id="v2_class_media_list", responses={200: ClassMediaSerializer(many=True), **ERRORS})
    def get(self, request, record_id: int):
        record = visible_class_records(request.user).filter(id=record_id).first()
        if record is None:
            raise NotFound()
        storage = _storage()
        return Response([
            _serialized_signed_media(actor_id=request.user.id, record_id=record.id, item=item, storage=storage)
            for item in available_class_media(record)
        ])

    @extend_schema(
        operation_id="v2_class_media_create", request=ClassMediaUploadSerializer,
        responses={201: ClassMediaSerializer, **ERRORS},
    )
    def post(self, request, record_id: int):
        if set(request.data) != {"file"} or len(request.data.getlist("file")) != 1:
            raise ValidationError(details={"field": "file", "code": "required_or_duplicate"})
        upload = self.validate(ClassMediaUploadSerializer(data=request.data))["file"]
        media_type, content_type = detect_media_content(
            upload, allowed_mime_types=settings.MEDIA_STORAGE.allowed_mime_types,
        )
        storage = _storage()
        item = upload_class_media(
            actor_account_id=request.user.id, record_id=record_id,
            media_type=media_type, content_type=content_type,
            original_filename=clean_display_filename(upload.name), file_size=upload.size,
            stream=upload, storage=storage,
        )
        return Response(_serialized_signed_media(
            actor_id=request.user.id, record_id=record_id, item=item, storage=storage,
        ), status=201)


class V2ClassMediaDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_class_media_update", request=ClassMediaUpdateSerializer,
        responses={200: ClassMediaSerializer, **ERRORS},
    )
    def patch(self, request, record_id: int, media_id: int):
        data = self.validate(ClassMediaUpdateSerializer(data=request.data, partial=True))
        item = update_class_media(
            actor_account_id=request.user.id, record_id=record_id, media_id=media_id, **data,
        )
        storage = _storage()
        return Response(_serialized_signed_media(
            actor_id=request.user.id, record_id=record_id, item=item, storage=storage,
        ))

    @extend_schema(operation_id="v2_class_media_destroy", request=None, responses={204: None, **ERRORS})
    def delete(self, request, record_id: int, media_id: int):
        delete_class_media(
            actor_account_id=request.user.id, record_id=record_id, media_id=media_id,
            storage=_storage(),
        )
        return Response(status=204)
