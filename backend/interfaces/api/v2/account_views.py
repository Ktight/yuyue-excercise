from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.accounts import create_v2_account
from application.errors import ValidationError
from application.queries.v2_accounts import visible_accounts
from apps.accounts.models import UserAccount
from interfaces.api.auth.views import ApplicationAPIView

from .account_serializers import V2UserCreateSerializer
from .authentication import TenantJWTAuthentication
from .auth_serializers import V2UserListSerializer, V2UserSerializer, serialize_v2_user
from .pagination import PAGE_PARAMETER


class V2UserCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_users_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("q", str, description="按姓名或手机号搜索。"),
            OpenApiParameter(
                "role",
                str,
                enum=UserAccount.PlatformRole.values,
                description="按五类互斥角色筛选。",
            ),
        ],
        responses={200: V2UserListSerializer},
    )
    def get(self, request):
        allowed = {"q", "role", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(
                code="invalid_request",
                details={"fields": {field: [{"code": "unknown_field", "message": "未知参数。"}] for field in sorted(unknown)}},
            )
        accounts = visible_accounts(request.user)
        role = request.query_params.get("role")
        if role is not None:
            if role not in UserAccount.PlatformRole.values:
                raise ValidationError(details={"field": "role", "code": "invalid_choice"})
            accounts = accounts.filter(platform_role=role)
        query = request.query_params.get("q", "").strip()
        if query:
            accounts = accounts.filter(Q(name__icontains=query) | Q(mobile__icontains=query))
        return self.paginated_response(request, accounts.order_by("id"), serialize_v2_user)

    @extend_schema(
        operation_id="v2_users_create",
        request=V2UserCreateSerializer,
        responses={201: V2UserSerializer},
    )
    def post(self, request):
        data = self.validate(V2UserCreateSerializer(data=request.data))
        company_id = data.get("company_id")
        if request.user.platform_role != UserAccount.PlatformRole.SUPER_ADMIN and company_id is None:
            company_id = request.user.company_id
        account = create_v2_account(
            actor_account_id=request.user.id,
            mobile=data["mobile"],
            password=data["password"],
            name=data["name"],
            platform_role=data["role"],
            company_id=company_id,
            primary_store_id=data.get("primary_store_id"),
            status=data["status"],
            membership_kind=data.get("membership_kind"),
            membership_starts_on=data.get("membership_starts_on"),
            membership_expires_on=data.get("membership_expires_on"),
            membership_balance=data["membership_balance"],
        )
        return Response(serialize_v2_user(account), status=status.HTTP_201_CREATED)
