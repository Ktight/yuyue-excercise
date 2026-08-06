"""Phase 2 authentication and tenant-aware user management API views."""

from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from core.constants import UserRole
from core.exceptions import ResourceNotFound
from core.permissions import IsCompanyAdmin
from core.responses import success_response
from core.throttles import BusinessMutationRateThrottle

from .models import User
from .services import (
    issue_refresh_token,
    record_security_event,
    revoke_user_sessions,
)
from .serializers import (
    ContractTokenRefreshSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordChangeSerializer,
    ResetPasswordSerializer,
    UserListSerializer,
    UserProfileSerializer,
    UserSerializer,
    UserUpdateSerializer,
    token_lifetime_payload,
)
from .throttles import (
    CredentialActionRateThrottle,
    LoginIPRateThrottle,
    LoginPhoneRateThrottle,
    TokenRefreshIPRateThrottle,
)


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginIPRateThrottle, LoginPhoneRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = issue_refresh_token(user)
        return success_response(
            data={
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),
                'token_type': 'Bearer',
                **token_lifetime_payload(),
                'user': UserSerializer(user).data,
            }
        )


class RefreshView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [TokenRefreshIPRateThrottle]

    def post(self, request):
        serializer = ContractTokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success_response(data=serializer.validated_data)


class LogoutView(APIView):
    throttle_classes = [CredentialActionRateThrottle]

    def post(self, request):
        serializer = LogoutSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=None, message='退出登录成功')


class CurrentUserView(APIView):
    throttle_classes = [BusinessMutationRateThrottle]

    def get(self, request):
        return success_response(data=UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=UserSerializer(request.user).data)


class PasswordChangeView(APIView):
    throttle_classes = [CredentialActionRateThrottle]

    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        revoke_user_sessions(request.user)
        record_security_event(
            'password_changed',
            request=request,
            actor=request.user,
            target=request.user,
        )
        return success_response(data=None, message='密码修改成功')


class TenantUserQuerysetMixin:
    """Apply role, tenant, search, filter and ordering constraints."""

    ordering_fields = {'name', '-name', 'id', '-id'}

    def get_queryset(self):
        queryset = User.objects.all()
        if self.request.user.role != UserRole.SUPER_ADMIN:
            queryset = queryset.filter(company_id=self.request.user.company_id)

        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(phone__icontains=search))

        role = self.request.query_params.get('role')
        if role:
            valid_roles = {value for value, _ in UserRole.CHOICES}
            if role not in valid_roles:
                raise ValidationError({'role': ['无效的用户角色。']})
            queryset = queryset.filter(role=role)

        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            normalized = is_active.lower()
            if normalized not in {'true', 'false', '1', '0'}:
                raise ValidationError({'is_active': ['必须为布尔值。']})
            queryset = queryset.filter(is_active=normalized in {'true', '1'})

        store_id = self.request.query_params.get('store_id')
        if store_id is not None:
            try:
                store_id = int(store_id)
            except ValueError:
                raise ValidationError({'store_id': ['必须为整数。']}) from None
            if store_id < 1:
                raise ValidationError({'store_id': ['必须大于或等于 1。']})
            queryset = queryset.filter(store_id=store_id)

        ordering = self.request.query_params.get('ordering', 'id')
        if ordering not in self.ordering_fields:
            raise ValidationError({'ordering': ['不支持的排序字段。']})
        return queryset.order_by(ordering)


class UserListCreateView(TenantUserQuerysetMixin, ListCreateAPIView):
    http_method_names = ['get', 'post', 'head', 'options']
    permission_classes = [IsCompanyAdmin]
    throttle_classes = [BusinessMutationRateThrottle]

    def get_serializer_class(self):
        return UserListSerializer if self.request.method == 'POST' else UserSerializer

    def perform_create(self, serializer):
        self.created_user = serializer.save()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return success_response(
            data=UserSerializer(self.created_user).data,
            status=status.HTTP_201_CREATED,
        )


class UserDetailView(TenantUserQuerysetMixin, RetrieveUpdateAPIView):
    http_method_names = ['get', 'patch', 'head', 'options']
    permission_classes = [IsCompanyAdmin]
    throttle_classes = [BusinessMutationRateThrottle]
    lookup_url_kwarg = 'user_id'

    def get_object(self):
        try:
            return self.get_queryset().get(pk=self.kwargs['user_id'])
        except User.DoesNotExist:
            raise ResourceNotFound(
                code='USER_NOT_FOUND',
                message='用户不存在',
            ) from None

    def retrieve(self, request, *args, **kwargs):
        return success_response(data=UserSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        user = self.get_object()
        self.ensure_target_is_manageable(request.user, user)
        previous_security_scope = (
            user.role,
            user.store_id,
            user.is_active,
            user.account_status,
        )
        serializer = UserUpdateSerializer(
            user,
            data=request.data,
            partial=partial,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            serializer.save()
            current_security_scope = (
                user.role,
                user.store_id,
                user.is_active,
                user.account_status,
            )
            if current_security_scope != previous_security_scope:
                revoke_user_sessions(user)
                record_security_event(
                    'account_security_scope_changed',
                    request=request,
                    actor=request.user,
                    target=user,
                    metadata={
                        'previous_role': previous_security_scope[0],
                        'current_role': current_security_scope[0],
                        'previous_store_id': previous_security_scope[1],
                        'current_store_id': current_security_scope[1],
                        'active': current_security_scope[2],
                    },
                )
        return success_response(data=UserSerializer(user).data)

    @staticmethod
    def ensure_target_is_manageable(actor, target):
        if (
            actor.role == UserRole.COMPANY_ADMIN
            and actor.company_id != target.company_id
        ):
            raise PermissionDenied('只能管理当前公司的用户。')
        if (
            actor.role == UserRole.COMPANY_ADMIN
            and target.role not in {UserRole.STORE_MANAGER, UserRole.TRAINER}
        ):
            raise PermissionDenied('公司管理员只能管理门店经理或教练。')


class UserResetPasswordView(UserDetailView):
    http_method_names = ['post', 'options']
    throttle_classes = [CredentialActionRateThrottle]

    def post(self, request, *args, **kwargs):
        user = self.get_object()
        self.ensure_target_is_manageable(request.user, user)
        serializer = ResetPasswordSerializer(
            data=request.data,
            context={'request': request, 'target_user': user},
        )
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        revoke_user_sessions(user)
        record_security_event(
            'password_reset_by_admin',
            request=request,
            actor=request.user,
            target=user,
        )
        return success_response(data=None, message='密码重置成功')
