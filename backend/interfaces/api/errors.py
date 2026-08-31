from __future__ import annotations

from uuid import uuid4

from rest_framework import exceptions, status
from rest_framework.response import Response

from application.errors import (
    ApplicationError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationError,
)


def request_id_for(request) -> str:
    return request.headers.get("X-Request-ID") or uuid4().hex


def error_response(
    *, request, code: str, message: str, details: dict, status_code: int
) -> Response:
    request_id = request_id_for(request)
    response = Response(
        {
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": request_id,
            }
        },
        status=status_code,
    )
    response["X-Request-ID"] = request_id
    if status_code == status.HTTP_401_UNAUTHORIZED:
        response["WWW-Authenticate"] = "Session"
    return response


def response_for_application_error(*, request, error: ApplicationError) -> Response:
    if isinstance(error, AuthenticationError):
        status_code = status.HTTP_401_UNAUTHORIZED
    elif isinstance(error, AuthorizationError):
        status_code = status.HTTP_403_FORBIDDEN
    elif isinstance(error, NotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(error, ValidationError):
        status_code = status.HTTP_400_BAD_REQUEST
    elif isinstance(error, ConflictError):
        status_code = status.HTTP_409_CONFLICT
    elif isinstance(error, ServiceUnavailableError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    return error_response(
        request=request,
        code=error.code,
        message=error.message,
        details=error.details,
        status_code=status_code,
    )


def response_for_framework_error(*, request, error: Exception) -> Response | None:
    if isinstance(error, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        return error_response(
            request=request,
            code="authentication_required",
            message="请先登录。",
            details={},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if isinstance(error, exceptions.PermissionDenied):
        csrf_failed = str(error.detail).startswith("CSRF Failed:")
        return error_response(
            request=request,
            code="csrf_failed" if csrf_failed else "permission_denied",
            message="CSRF 校验失败。" if csrf_failed else "无权执行此操作。",
            details={},
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(error, exceptions.NotFound):
        return error_response(
            request=request,
            code="resource_not_found",
            message="资源不存在。",
            details={},
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(error, exceptions.MethodNotAllowed):
        return error_response(
            request=request,
            code="method_not_allowed",
            message="请求方法不受支持。",
            details={},
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    if isinstance(error, exceptions.UnsupportedMediaType):
        return error_response(
            request=request,
            code="unsupported_media_type",
            message="请求内容类型不受支持。",
            details={},
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    if isinstance(error, exceptions.ParseError):
        return error_response(
            request=request,
            code="invalid_request",
            message="请求内容无法解析。",
            details={},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return None


def internal_error_response(*, request) -> Response:
    return error_response(
        request=request,
        code="internal_error",
        message="服务暂时无法完成请求。",
        details={},
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
