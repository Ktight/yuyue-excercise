from django.db.models import Q
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.course_templates import create_course_template, delete_course_template, update_course_template
from application.errors import ValidationError
from application.queries.v2_course_templates import visible_course_templates
from apps.accounts.models import UserAccount
from apps.scheduling.models import CourseTemplate
from interfaces.api.auth.views import ApplicationAPIView

from .course_template_serializers import (
    V2CourseTemplateListSerializer, V2CourseTemplateSerializer,
    V2CourseTemplateWriteSerializer, serialize_course_template,
    V2CourseTemplateUpdateSerializer,
)
from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER


class V2CourseTemplateCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_course_templates_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("q", str), OpenApiParameter("category", str, enum=CourseTemplate.Category.values),
            OpenApiParameter("status", str, enum=CourseTemplate.Status.values),
        ],
        responses={200: V2CourseTemplateListSerializer},
    )
    def get(self, request):
        unknown = set(request.query_params) - {"q", "category", "status", "page"}
        if unknown:
            raise ValidationError(details={"fields": {field: [{"code": "unknown_field", "message": "未知参数。"}] for field in sorted(unknown)}})
        templates = visible_course_templates(request.user)
        category = request.query_params.get("category")
        if category:
            if category not in CourseTemplate.Category.values:
                raise ValidationError(details={"field": "category", "code": "invalid_choice"})
            templates = templates.filter(category=category)
        requested_status = request.query_params.get("status")
        if requested_status:
            if requested_status not in CourseTemplate.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            templates = templates.filter(status=requested_status)
        query = request.query_params.get("q", "").strip()
        if query:
            templates = templates.filter(Q(name__icontains=query) | Q(description__icontains=query))
        return self.paginated_response(
            request,
            templates.order_by("category", "name", "id"),
            serialize_course_template,
        )

    @extend_schema(operation_id="v2_course_templates_create", request=V2CourseTemplateWriteSerializer, responses={201: V2CourseTemplateSerializer})
    def post(self, request):
        data = self.validate(V2CourseTemplateWriteSerializer(data=request.data))
        template = create_course_template(
            actor_account_id=request.user.id,
            company_id=data.pop("company_id", None),
            **data,
        )
        return Response(serialize_course_template(template), status=201)


class V2CourseTemplateDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_course_templates_retrieve", responses={200: V2CourseTemplateSerializer})
    def get(self, request, template_id: int):
        template = visible_course_templates(request.user).filter(id=template_id).first()
        if template is None:
            raise NotFound()
        return Response(serialize_course_template(template))

    @extend_schema(operation_id="v2_course_templates_update", request=V2CourseTemplateUpdateSerializer, responses={200: V2CourseTemplateSerializer})
    def patch(self, request, template_id: int):
        template = visible_course_templates(request.user).filter(id=template_id).first()
        if template is None:
            raise NotFound()
        data = self.validate(V2CourseTemplateUpdateSerializer(data=request.data, partial=True))
        template = update_course_template(
            actor_account_id=request.user.id, template_id=template_id, values=data,
        )
        return Response(serialize_course_template(template))

    @extend_schema(operation_id="v2_course_templates_destroy", request=None, responses={204: None})
    def delete(self, request, template_id: int):
        template = visible_course_templates(request.user).filter(id=template_id).first()
        if template is None:
            raise NotFound()
        delete_course_template(actor_account_id=request.user.id, template_id=template_id)
        return Response(status=204)
