from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.views import TokenObtainPairView
from drf_spectacular.utils import extend_schema

from application.commands.auth import change_v2_password, update_v2_profile
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.errors import error_response

from .auth_serializers import (
    V2LoginSerializer,
    V2PasswordChangeSerializer,
    V2ProfilePatchSerializer,
    V2LoginResponseSerializer,
    V2LoginErrorEnvelopeSerializer,
    V2LoginAuthenticationFailed,
    V2TokenPairSerializer,
    V2TokenObtainPairSerializer,
    V2UserSerializer,
    serialize_v2_user,
)
from .authentication import TenantJWTAuthentication


class V2TokenObtainPairView(TokenObtainPairView):
    serializer_class = V2TokenObtainPairSerializer

    @extend_schema(
        operation_id="v2_token_create",
        request=V2TokenObtainPairSerializer,
        responses={200: V2TokenPairSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class V2LoginView(TokenObtainPairView):
    serializer_class = V2LoginSerializer

    def handle_exception(self, exc):
        if isinstance(exc, V2LoginAuthenticationFailed):
            response = error_response(
                request=self.request,
                code=exc.error_code,
                message=exc.public_message,
                details={},
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
            response["WWW-Authenticate"] = (
                self.get_authenticate_header(self.request) or "Bearer"
            )
            return response
        return super().handle_exception(exc)

    @extend_schema(
        operation_id="v2_login_create",
        request=V2LoginSerializer,
        responses={
            200: V2LoginResponseSerializer,
            401: V2LoginErrorEnvelopeSerializer,
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class V2ProfileView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_profile_retrieve", responses={200: V2UserSerializer})
    def get(self, request):
        return Response(serialize_v2_user(request.user))

    @extend_schema(
        operation_id="v2_profile_update",
        request=V2ProfilePatchSerializer,
        responses={200: V2UserSerializer},
    )
    def patch(self, request):
        data = self.validate(V2ProfilePatchSerializer(data=request.data))
        account = update_v2_profile(
            actor_account_id=request.user.id,
            values=data,
        )
        return Response(serialize_v2_user(account))


class V2PasswordView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_password_update",
        request=V2PasswordChangeSerializer,
        responses={204: None},
    )
    def patch(self, request):
        data = self.validate(V2PasswordChangeSerializer(data=request.data))
        change_v2_password(
            actor_account_id=request.user.id,
            current_password=data["current_password"],
            new_password=data["new_password"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
