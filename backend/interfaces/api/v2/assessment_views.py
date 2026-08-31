from rest_framework.exceptions import NotFound, PermissionDenied as FrameworkPermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from application.commands.assessments import create_assessment, update_assessment
from application.queries.v2_students import assessments_for, visible_students
from apps.accounts.models import UserAccount
from interfaces.api.auth.views import ApplicationAPIView

from .assessment_serializers import (
    V2AssessmentListSerializer, V2AssessmentSerializer, V2AssessmentWriteSerializer,
    serialize_assessment,
)
from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER


def _student_or_404(actor, student_id):
    student = visible_students(actor).filter(id=student_id).first()
    if student is None:
        raise NotFound()
    return student


def _require_write(actor, student):
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return
    if actor.platform_role == UserAccount.PlatformRole.TRAINER and student.primary_trainer_id == actor.id:
        return
    raise FrameworkPermissionDenied()


class V2AssessmentCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_assessments_list", parameters=[PAGE_PARAMETER], responses={200: V2AssessmentListSerializer})
    def get(self, request, student_id: int):
        student = _student_or_404(request.user, student_id)
        items = assessments_for(student)
        return self.paginated_response(request, items, serialize_assessment)

    @extend_schema(operation_id="v2_assessments_create", request=V2AssessmentWriteSerializer, responses={201: V2AssessmentSerializer})
    def post(self, request, student_id: int):
        student = _student_or_404(request.user, student_id)
        _require_write(request.user, student)
        data = self.validate(V2AssessmentWriteSerializer(data=request.data))
        item = create_assessment(actor_account_id=request.user.id, student_id=student_id, **data)
        return Response(serialize_assessment(item), status=201)


class V2AssessmentDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _item(self, request, student_id, assessment_id):
        student = _student_or_404(request.user, student_id)
        item = assessments_for(student).filter(id=assessment_id).first()
        if item is None:
            raise NotFound()
        return student, item

    @extend_schema(operation_id="v2_assessments_retrieve", responses={200: V2AssessmentSerializer})
    def get(self, request, student_id: int, assessment_id: int):
        _, item = self._item(request, student_id, assessment_id)
        return Response(serialize_assessment(item))

    @extend_schema(operation_id="v2_assessments_update", request=V2AssessmentWriteSerializer, responses={200: V2AssessmentSerializer})
    def patch(self, request, student_id: int, assessment_id: int):
        student, _ = self._item(request, student_id, assessment_id)
        _require_write(request.user, student)
        data = self.validate(V2AssessmentWriteSerializer(data=request.data, partial=True))
        item = update_assessment(
            actor_account_id=request.user.id, student_id=student_id,
            assessment_id=assessment_id, values=data,
        )
        return Response(serialize_assessment(item))
