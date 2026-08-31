import logging
from collections.abc import Mapping

from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import exceptions, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from application.commands.auth import change_password, login_session, logout_session
from application.errors import ApplicationError, ValidationError
from application.queries.auth import current_identity
from interfaces.api.errors import (
    internal_error_response,
    response_for_application_error,
    response_for_framework_error,
)

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    serialize_identity,
    validation_details,
)
from interfaces.api.schema import NO_CONTENT, IdentityEnvelopeSerializer, error_responses


logger = logging.getLogger(__name__)


class CsrfEnforcedSessionAuthentication(SessionAuthentication):
    """Apply CSRF even before an anonymous login establishes a session."""

    def authenticate(self, request):
        self.enforce_csrf(request)
        return super().authenticate(request)


class ApplicationAPIView(APIView):
    def handle_exception(self, exc):
        if isinstance(exc, ApplicationError):
            return response_for_application_error(request=self.request, error=exc)
        framework_response = response_for_framework_error(
            request=self.request,
            error=exc,
        )
        if framework_response is not None:
            return framework_response
        logger.exception("Unhandled authentication API error", exc_info=exc)
        return internal_error_response(request=self.request)

    @staticmethod
    def validate(serializer):
        unknown_fields = (
            set(serializer.initial_data) - set(serializer.fields)
            if isinstance(serializer.initial_data, Mapping)
            else set()
        )
        if unknown_fields:
            raise ValidationError(
                code="invalid_request",
                details={
                    "fields": {
                        field: [
                            {
                                "code": "unknown_field",
                                "message": "未知字段。",
                            }
                        ]
                        for field in sorted(unknown_fields)
                    }
                },
            )
        if not serializer.is_valid():
            raise ValidationError(details=validation_details(serializer))
        return serializer.validated_data

    @staticmethod
    def paginate(request, items):
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(items, request)
        return paginator, page

    @classmethod
    def paginated_response(cls, request, items, serialize):
        """Apply the API-wide fixed page-number contract to a collection."""

        paginator, page = cls.paginate(request, items)
        return paginator.get_paginated_response([serialize(item) for item in page])


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(ApplicationAPIView):
    authentication_classes = [CsrfEnforcedSessionAuthentication]
    permission_classes = [AllowAny]

    @extend_schema(operation_id="auth_session_retrieve", responses={200: IdentityEnvelopeSerializer, **error_responses(401, 500)})
    def get(self, request):
        identity = current_identity(request=request._request)
        return Response({"data": serialize_identity(identity)})

    @extend_schema(operation_id="auth_session_create", request=LoginSerializer, responses={200: IdentityEnvelopeSerializer, **error_responses(400, 401, 403, 415, 500)})
    def post(self, request):
        data = self.validate(LoginSerializer(data=request.data))
        identity = login_session(
            request=request._request,
            login=data["login"],
            password=data["password"],
        )
        return Response({"data": serialize_identity(identity)})

    @extend_schema(operation_id="auth_session_destroy", request=None, responses={204: NO_CONTENT, **error_responses(403, 500)})
    def delete(self, request):
        logout_session(request=request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CredentialsView(ApplicationAPIView):
    authentication_classes = [CsrfEnforcedSessionAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="auth_credentials_update", request=ChangePasswordSerializer, responses={200: IdentityEnvelopeSerializer, **error_responses(400, 401, 403, 415, 500)})
    def patch(self, request):
        data = self.validate(ChangePasswordSerializer(data=request.data))
        identity = change_password(
            request=request._request,
            current_password=data["current_password"],
            new_password=data["new_password"],
        )
        return Response({"data": serialize_identity(identity)})
