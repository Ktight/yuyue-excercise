from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, PolymorphicProxySerializer, extend_schema

from application.commands.v2_alerts import (
    ignore_alert,
    mark_alert_read,
    mark_all_alerts_read,
)
from application.errors import ValidationError
from application.queries.v2_analytics import get_alerts, get_dashboard
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.schema import error_responses

from .analytics_serializers import (
    AlertListSerializer,
    AlertReadAllSerializer,
    AlertReceiptSerializer,
    DashboardQuerySerializer,
    ManagementDashboardSerializer,
    StudentDashboardSerializer,
    TrainerDashboardSerializer,
)
from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER


ERRORS = error_responses(400, 401, 403, 404, 409, 500)


def _query_value(request, name: str):
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError(details={"field": name, "code": "multiple_values"})
    return values[0] if values else None


def serialize_receipt(receipt):
    return {
        "alert_key": receipt.alert_key,
        "status": receipt.status,
        "disposed_at": receipt.disposed_at.isoformat(),
    }


class V2DashboardView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_dashboard_retrieve",
        parameters=[DashboardQuerySerializer],
        responses={
            200: PolymorphicProxySerializer(
                component_name="V2Dashboard",
                serializers=[
                    ManagementDashboardSerializer,
                    TrainerDashboardSerializer,
                    StudentDashboardSerializer,
                ],
                resource_type_field_name=None,
            ),
            **ERRORS,
        },
    )
    def get(self, request):
        unknown = set(request.query_params) - {"start_date", "end_date"}
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field", "message": "未知参数。"}]
                for name in sorted(unknown)
            }})
        data = self.validate(DashboardQuerySerializer(data={
            name: _query_value(request, name)
            for name in ("start_date", "end_date")
            if _query_value(request, name) is not None
        }))
        try:
            payload = get_dashboard(request.user, **data)
        except ValueError as exc:
            code = str(exc)
            messages = {
                "date_order": "开始日期不能晚于结束日期。",
                "future_end_date": "结束日期不能晚于今天。",
                "date_range_too_large": "看板统计区间最多为 366 个自然日。",
                "unsupported_role": "账号角色不支持看板。",
            }
            raise ValidationError(
                code=code,
                message=messages.get(code, "看板查询参数无效。"),
            ) from exc
        return Response(payload)


class V2AlertCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_alerts_list",
        parameters=[PAGE_PARAMETER, OpenApiParameter(
            "disposition", str, enum=["all", "unread", "read"],
            description="筛选未读或已读；已忽略提醒始终隐藏。",
        )],
        responses={200: AlertListSerializer, **ERRORS},
    )
    def get(self, request):
        unknown = set(request.query_params) - {"disposition", "page"}
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field", "message": "未知参数。"}]
                for name in sorted(unknown)
            }})
        disposition = _query_value(request, "disposition") or "all"
        if disposition not in {"all", "unread", "read"}:
            raise ValidationError(
                code="invalid_disposition",
                details={"field": "disposition"},
            )
        payload = get_alerts(request.user, disposition=disposition)
        paginator, page = self.paginate(request, payload["results"])
        response = paginator.get_paginated_response(page)
        response.data["unread_count"] = payload["unread_count"]
        return response


class V2AlertReadView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_alert_read",
        request=None,
        responses={200: AlertReceiptSerializer, **ERRORS},
    )
    def post(self, request, alert_key: str):
        if request.data:
            raise ValidationError(code="invalid_request", message="请求体必须为空。")
        return Response(serialize_receipt(mark_alert_read(
            actor_account_id=request.user.id, alert_key=alert_key,
        )))


class V2AlertIgnoreView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_alert_ignore",
        request=None,
        responses={200: AlertReceiptSerializer, **ERRORS},
    )
    def post(self, request, alert_key: str):
        if request.data:
            raise ValidationError(code="invalid_request", message="请求体必须为空。")
        return Response(serialize_receipt(ignore_alert(
            actor_account_id=request.user.id, alert_key=alert_key,
        )))


class V2AlertReadAllView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_alerts_read_all",
        request=None,
        responses={200: AlertReadAllSerializer, **ERRORS},
    )
    def post(self, request):
        if request.data:
            raise ValidationError(code="invalid_request", message="请求体必须为空。")
        return Response(mark_all_alerts_read(actor_account_id=request.user.id))
