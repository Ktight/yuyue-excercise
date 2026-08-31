from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.v2_feedback_reports import (
    create_stage_report,
    create_student_feedback,
    preview_stage_report,
    publish_stage_report,
    refresh_stage_report,
    update_stage_report,
    update_student_feedback,
)
from application.errors import ValidationError
from application.queries.v2_feedback_reports import (
    feedback_queryset,
    report_queryset,
    visible_feedback,
    visible_reports,
)
from apps.accounts.models import UserAccount
from apps.feedback.models import StageReport, StudentFeedback
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.schema import error_responses

from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER
from .feedback_report_serializers import (
    StageReportCreateSerializer,
    StageReportListSerializer,
    StageReportPreviewQuerySerializer,
    StageReportSerializer,
    StageReportSnapshotSerializer,
    StageReportUpdateSerializer,
    StudentFeedbackCreateSerializer,
    StudentFeedbackListSerializer,
    StudentFeedbackSerializer,
    StudentFeedbackUpdateSerializer,
)


ERRORS = error_responses(400, 401, 403, 404, 409, 500)


def _query_value(request, name: str):
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError(details={"field": name, "code": "multiple_values"})
    return values[0] if values else None


def _positive_id(request, name: str):
    value = _query_value(request, name)
    if value is None:
        return None
    if not value.isascii() or not value.isdecimal() or int(value) < 1:
        raise ValidationError(details={"field": name, "code": "invalid_integer"})
    return int(value)


def _boolean(request, name: str):
    value = _query_value(request, name)
    if value is None:
        return None
    if value not in {"true", "false"}:
        raise ValidationError(details={"field": name, "code": "invalid_boolean"})
    return value == "true"


def serialize_feedback(item: StudentFeedback):
    return {
        "id": str(item.id),
        "company_id": str(item.company_id),
        "class_record_id": str(item.class_record_id),
        "class_record": {
            "id": str(item.class_record_id),
            "class_date": item.class_record.class_date.isoformat(),
            "theme": item.class_record.theme,
            "trainer_id": str(item.class_record.trainer_id),
            "trainer_name": item.class_record.trainer.name,
        },
        "student_id": str(item.student_id),
        "student": {
            "id": str(item.student_id),
            "name": item.student.account.name,
            "mobile": item.student.account.mobile,
        },
        "feeling": item.feeling,
        "improvement_note": item.improvement_note,
        "comment": item.comment,
        "photos": item.photos,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


class V2StudentFeedbackCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_student_feedbacks_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("class_record_id", int), OpenApiParameter("student_id", int),
            OpenApiParameter("trainer_id", int),
            OpenApiParameter("feeling", str, enum=StudentFeedback.Feeling.values),
            OpenApiParameter("has_photos", bool),
        ],
        responses={200: StudentFeedbackListSerializer, **ERRORS},
    )
    def get(self, request):
        allowed = {"class_record_id", "student_id", "trainer_id", "feeling", "has_photos", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field", "message": "未知参数。"}] for name in sorted(unknown)
            }})
        queryset = visible_feedback(request.user)
        for name in ("class_record_id", "student_id"):
            value = _positive_id(request, name)
            if value is not None:
                queryset = queryset.filter(**{name: value})
        trainer_id = _positive_id(request, "trainer_id")
        if trainer_id is not None:
            queryset = queryset.filter(class_record__trainer_id=trainer_id)
        feeling = _query_value(request, "feeling")
        if feeling is not None:
            if feeling not in StudentFeedback.Feeling.values:
                raise ValidationError(details={"field": "feeling", "code": "invalid_choice"})
            queryset = queryset.filter(feeling=feeling)
        has_photos = _boolean(request, "has_photos")
        if has_photos is not None:
            queryset = queryset.exclude(photos=[]) if has_photos else queryset.filter(photos=[])
        return self.paginated_response(request, queryset, serialize_feedback)

    @extend_schema(
        operation_id="v2_student_feedbacks_create",
        request=StudentFeedbackCreateSerializer,
        responses={201: StudentFeedbackSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(StudentFeedbackCreateSerializer(data=request.data))
        item = create_student_feedback(actor_account_id=request.user.id, **data)
        return Response(serialize_feedback(feedback_queryset().get(id=item.id)), status=201)


class V2StudentFeedbackDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, feedback_id):
        item = visible_feedback(request.user).filter(id=feedback_id).first()
        if item is None:
            raise NotFound()
        return item

    @extend_schema(operation_id="v2_student_feedbacks_retrieve", responses={200: StudentFeedbackSerializer, **ERRORS})
    def get(self, request, feedback_id: int):
        return Response(serialize_feedback(self._get(request, feedback_id)))

    @extend_schema(
        operation_id="v2_student_feedbacks_update",
        request=StudentFeedbackUpdateSerializer,
        responses={200: StudentFeedbackSerializer, **ERRORS},
    )
    def patch(self, request, feedback_id: int):
        self._get(request, feedback_id)
        data = self.validate(StudentFeedbackUpdateSerializer(data=request.data, partial=True))
        item = update_student_feedback(actor_account_id=request.user.id, feedback_id=feedback_id, values=data)
        return Response(serialize_feedback(feedback_queryset().get(id=item.id)))


def serialize_report(item: StageReport):
    return {
        "id": str(item.id),
        "company_id": str(item.company_id),
        "student_id": str(item.student_id),
        "student": {"id": str(item.student_id), "name": item.student.account.name, "mobile": item.student.account.mobile},
        "generated_by_id": str(item.generated_by_id),
        "generated_by": {"id": str(item.generated_by_id), "name": item.generated_by.name},
        "version": item.version,
        "start_date": item.start_date.isoformat(),
        "end_date": item.end_date.isoformat(),
        "snapshot": item.snapshot,
        "trainer_comment": item.trainer_comment,
        "next_stage_advice": item.next_stage_advice,
        "status": item.status,
        "published_at": item.published_at.isoformat() if item.published_at else None,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


class V2StageReportCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_stage_reports_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("student_id", int), OpenApiParameter("trainer_id", int),
            OpenApiParameter("status", str, enum=StageReport.Status.values),
        ],
        responses={200: StageReportListSerializer, **ERRORS},
    )
    def get(self, request):
        allowed = {"student_id", "trainer_id", "status", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        queryset = visible_reports(request.user)
        student_id = _positive_id(request, "student_id")
        if student_id is not None:
            queryset = queryset.filter(student_id=student_id)
        trainer_id = _positive_id(request, "trainer_id")
        if trainer_id is not None:
            queryset = queryset.filter(generated_by_id=trainer_id)
        status = _query_value(request, "status")
        if status is not None:
            if status not in StageReport.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status)
        return self.paginated_response(request, queryset, serialize_report)

    @extend_schema(
        operation_id="v2_stage_reports_create",
        request=StageReportCreateSerializer,
        responses={201: StageReportSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(StageReportCreateSerializer(data=request.data))
        item = create_stage_report(actor_account_id=request.user.id, **data)
        return Response(serialize_report(report_queryset().get(id=item.id)), status=201)


class V2StageReportPreviewView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_stage_reports_preview",
        parameters=[
            OpenApiParameter("student_id", int, required=True),
            OpenApiParameter("start_date", str, required=True),
            OpenApiParameter("end_date", str, required=True),
        ],
        responses={200: StageReportSnapshotSerializer, **ERRORS},
    )
    def get(self, request):
        if set(request.query_params) - {"student_id", "start_date", "end_date"}:
            raise ValidationError(details={"field": "query", "code": "unknown_field"})
        data = self.validate(StageReportPreviewQuerySerializer(data={
            name: _query_value(request, name) for name in ("student_id", "start_date", "end_date")
        }))
        return Response(preview_stage_report(actor_account_id=request.user.id, **data))


class V2StageReportDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, report_id):
        item = visible_reports(request.user).filter(id=report_id).first()
        if item is None:
            raise NotFound()
        return item

    @extend_schema(operation_id="v2_stage_reports_retrieve", responses={200: StageReportSerializer, **ERRORS})
    def get(self, request, report_id: int):
        return Response(serialize_report(self._get(request, report_id)))

    @extend_schema(
        operation_id="v2_stage_reports_update",
        request=StageReportUpdateSerializer,
        responses={200: StageReportSerializer, **ERRORS},
    )
    def patch(self, request, report_id: int):
        self._get(request, report_id)
        data = self.validate(StageReportUpdateSerializer(data=request.data, partial=True))
        item = update_stage_report(actor_account_id=request.user.id, report_id=report_id, values=data)
        return Response(serialize_report(report_queryset().get(id=item.id)))


class _V2StageReportActionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]
    command = None

    def transition(self, request, report_id):
        if request.data:
            raise ValidationError(details={"field": "request", "code": "must_be_empty"})
        if not visible_reports(request.user).filter(id=report_id).exists():
            raise NotFound()
        item = self.command(actor_account_id=request.user.id, report_id=report_id)
        return Response(serialize_report(report_queryset().get(id=item.id)))


class V2StageReportRefreshView(_V2StageReportActionView):
    command = staticmethod(refresh_stage_report)

    @extend_schema(operation_id="v2_stage_reports_refresh", request=None, responses={200: StageReportSerializer, **ERRORS})
    def post(self, request, report_id: int):
        return self.transition(request, report_id)


class V2StageReportPublishView(_V2StageReportActionView):
    command = staticmethod(publish_stage_report)

    @extend_schema(operation_id="v2_stage_reports_publish", request=None, responses={200: StageReportSerializer, **ERRORS})
    def post(self, request, report_id: int):
        return self.transition(request, report_id)
