from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.v2_training_plans import (
    complete_training_plan,
    create_training_plan,
    delete_training_plan,
    pause_training_plan,
    resume_training_plan,
    update_training_plan,
)
from application.queries.v2_training_plans import (
    calculate_plan_progress,
    calculate_plan_progress_batch,
    linked_class_records_page,
    training_plan_queryset,
    visible_training_plans,
)
from application.errors import ValidationError
from apps.accounts.models import UserAccount
from apps.training.models import ClassRecord, TrainingPlan
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.schema import error_responses

from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER
from .training_plan_serializers import (
    TrainingPlanCreateSerializer,
    TrainingPlanListSerializer,
    TrainingPlanSerializer,
    TrainingPlanUpdateSerializer,
)


ERRORS = error_responses(400, 401, 403, 404, 409, 500)


def _query_value(request, name: str):
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError(details={"field": name, "code": "multiple_values"})
    return values[0] if values else None


def _positive_query(request, name: str, *, default=None, maximum=None):
    value = _query_value(request, name)
    if value is None:
        return default
    if not value.isascii() or not value.isdecimal() or int(value) < 0:
        raise ValidationError(details={"field": name, "code": "invalid_integer"})
    parsed = int(value)
    if name.endswith("_id") and parsed < 1:
        raise ValidationError(details={"field": name, "code": "invalid_integer"})
    if maximum is not None and parsed > maximum:
        raise ValidationError(details={"field": name, "code": "out_of_range"})
    return parsed


def serialize_training_plan(plan, *, actor=None, linked_limit=None, linked_offset=0, progress=None):
    data = {
        "id": str(plan.id),
        "company_id": str(plan.company_id),
        "student_id": str(plan.student_id),
        "student_name": plan.student.account.name,
        "trainer_id": str(plan.trainer_id),
        "trainer_name": plan.trainer.name,
        "title": plan.title,
        "start_date": plan.start_date.isoformat(),
        "end_date": plan.end_date.isoformat(),
        "target_frequency_per_week": plan.target_frequency_per_week,
        "goal_description": plan.goal_description,
        "focus_tags": plan.focus_tags,
        "next_session_number": plan.next_session_number,
        "status": plan.status,
        "progress": progress if progress is not None else calculate_plan_progress(plan),
        "created_at": plan.created_at.isoformat(),
        "updated_at": plan.updated_at.isoformat(),
    }
    if linked_limit is not None:
        data["linked_records"] = linked_class_records_page(
            plan=plan, actor=actor, limit=linked_limit, offset=linked_offset,
        )
    return data


class V2TrainingPlanCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_training_plans_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("student_id", int),
            OpenApiParameter("trainer_id", int),
            OpenApiParameter("status", str, enum=TrainingPlan.Status.values),
        ],
        responses={200: TrainingPlanListSerializer, **ERRORS},
    )
    def get(self, request):
        allowed = {"student_id", "trainer_id", "status", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field", "message": "未知参数。"}]
                for name in sorted(unknown)
            }})
        queryset = visible_training_plans(request.user)
        for name in ("student_id", "trainer_id"):
            value = _positive_query(request, name)
            if value is not None:
                queryset = queryset.filter(**{name: value})
        status = _query_value(request, "status")
        if status is not None:
            if status not in TrainingPlan.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status)
        paginator, page = self.paginate(request, queryset)
        plans = list(page)
        progress = calculate_plan_progress_batch(plans)
        return paginator.get_paginated_response([
            serialize_training_plan(item, progress=progress[item.id]) for item in plans
        ])

    @extend_schema(
        operation_id="v2_training_plans_create",
        request=TrainingPlanCreateSerializer,
        responses={201: TrainingPlanSerializer, **ERRORS},
    )
    def post(self, request):
        data = self.validate(TrainingPlanCreateSerializer(data=request.data))
        plan = create_training_plan(actor_account_id=request.user.id, **data)
        return Response(serialize_training_plan(training_plan_queryset().get(id=plan.id)), status=201)


class V2TrainingPlanDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, plan_id):
        item = visible_training_plans(request.user).filter(id=plan_id).first()
        if item is None:
            raise NotFound()
        return item

    @extend_schema(
        operation_id="v2_training_plans_retrieve",
        parameters=[
            OpenApiParameter("linked_records_limit", int, description="1–100，默认 20"),
            OpenApiParameter("linked_records_offset", int, description="从 0 开始，默认 0"),
        ],
        responses={200: TrainingPlanSerializer, **ERRORS},
    )
    def get(self, request, plan_id: int):
        unknown = set(request.query_params) - {"linked_records_limit", "linked_records_offset"}
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field", "message": "未知参数。"}]
                for name in sorted(unknown)
            }})
        limit = _positive_query(request, "linked_records_limit", default=20, maximum=100)
        if limit < 1:
            raise ValidationError(details={"field": "linked_records_limit", "code": "out_of_range"})
        offset = _positive_query(request, "linked_records_offset", default=0)
        return Response(serialize_training_plan(
            self._get(request, plan_id), actor=request.user,
            linked_limit=limit, linked_offset=offset,
        ))

    @extend_schema(
        operation_id="v2_training_plans_update",
        request=TrainingPlanUpdateSerializer,
        responses={200: TrainingPlanSerializer, **ERRORS},
    )
    def patch(self, request, plan_id: int):
        self._get(request, plan_id)
        data = self.validate(TrainingPlanUpdateSerializer(data=request.data, partial=True))
        plan = update_training_plan(actor_account_id=request.user.id, plan_id=plan_id, values=data)
        return Response(serialize_training_plan(training_plan_queryset().get(id=plan.id)))

    @extend_schema(operation_id="v2_training_plans_destroy", request=None, responses={204: None, **ERRORS})
    def delete(self, request, plan_id: int):
        self._get(request, plan_id)
        delete_training_plan(actor_account_id=request.user.id, plan_id=plan_id)
        return Response(status=204)


class _V2TrainingPlanActionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    command = None

    def transition(self, request, plan_id: int):
        if request.data:
            raise ValidationError(details={"field": "request", "code": "must_be_empty"})
        if not visible_training_plans(request.user).filter(id=plan_id).exists():
            raise NotFound()
        plan = self.command(actor_account_id=request.user.id, plan_id=plan_id)
        return Response(serialize_training_plan(training_plan_queryset().get(id=plan.id)))


class V2TrainingPlanPauseView(_V2TrainingPlanActionView):
    command = staticmethod(pause_training_plan)

    @extend_schema(operation_id="v2_training_plans_pause", request=None, responses={200: TrainingPlanSerializer, **ERRORS})
    def post(self, request, plan_id: int):
        return self.transition(request, plan_id)


class V2TrainingPlanResumeView(_V2TrainingPlanActionView):
    command = staticmethod(resume_training_plan)

    @extend_schema(operation_id="v2_training_plans_resume", request=None, responses={200: TrainingPlanSerializer, **ERRORS})
    def post(self, request, plan_id: int):
        return self.transition(request, plan_id)


class V2TrainingPlanCompleteView(_V2TrainingPlanActionView):
    command = staticmethod(complete_training_plan)

    @extend_schema(operation_id="v2_training_plans_complete", request=None, responses={200: TrainingPlanSerializer, **ERRORS})
    def post(self, request, plan_id: int):
        return self.transition(request, plan_id)
