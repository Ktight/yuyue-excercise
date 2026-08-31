from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ApplicationError(Exception):
    """Stable application-layer error safe for interface adapters to map."""

    code = "application_error"
    default_message = "操作失败。"

    def __init__(
        self,
        message: str | None = None,
        *,
        details: Mapping[str, Any] | None = None,
        code: str | None = None,
    ) -> None:
        self.code = code or type(self).code
        self.message = message or self.default_message
        self.details = dict(details or {})
        super().__init__(self.message)


class AuthenticationError(ApplicationError):
    """The caller could not establish a valid authenticated identity."""


class AuthenticationRequired(AuthenticationError):
    code = "authentication_required"
    default_message = "请先登录。"


class InvalidCredentials(AuthenticationError):
    code = "invalid_credentials"
    default_message = "登录凭证无效。"


class AuthorizationError(ApplicationError):
    """The identity is known but cannot perform the requested action."""


class PermissionDenied(AuthorizationError):
    code = "permission_denied"
    default_message = "无权执行此操作。"


class NotFoundError(ApplicationError):
    code = "resource_not_found"
    default_message = "资源不存在。"


class ValidationError(ApplicationError):
    code = "validation_error"
    default_message = "提交的数据无效。"


class ConflictError(ApplicationError):
    code = "business_conflict"
    default_message = "当前状态不允许执行此操作。"


class ServiceUnavailableError(ApplicationError):
    code = "service_unavailable"
    default_message = "服务暂时不可用，请稍后重试。"
