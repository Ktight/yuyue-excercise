from collections.abc import Mapping
from urllib.parse import urlencode

from django.core import signing
from application.commands.accounts import (
    add_account_role,
    create_account,
    remove_account_role,
    set_account_status,
)
from application.errors import ValidationError
from application.queries.accounts import account_detail, list_accounts
from interfaces.api.auth.views import ApplicationAPIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from .serializers import (
    CreateAccountSerializer,
    UpdateAccountSerializer,
    serialize_account,
)
from interfaces.api.schema import NO_CONTENT, AccountEnvelopeSerializer, AccountListEnvelopeSerializer, error_responses, id_parameter, pagination_parameters


def _actor_id(request) -> int:
    return request.user.id


def _invalid_parameter(*, field: str, code: str, message: str) -> ValidationError:
    return ValidationError(
        code="invalid_request",
        details={"fields": {field: [{"code": code, "message": message}]}},
    )


CURSOR_SALT = "accounts-list-v1"


def _encode_cursor(account_id: int) -> str:
    return signing.dumps({"after_id": account_id}, salt=CURSOR_SALT, compress=True)


def _decode_cursor(cursor: str) -> int:
    try:
        payload = signing.loads(cursor, salt=CURSOR_SALT)
    except (signing.BadSignature, TypeError, ValueError):
        raise _invalid_parameter(
            field="cursor",
            code="invalid_cursor",
            message="游标无效。",
        ) from None
    if (
        not isinstance(payload, dict)
        or type(payload.get("after_id")) is not int
        or payload["after_id"] <= 0
        or _encode_cursor(payload["after_id"]) != cursor
    ):
        raise _invalid_parameter(
            field="cursor",
            code="invalid_cursor",
            message="游标无效。",
        )
    return payload["after_id"]


def _pagination_parameters(request) -> tuple[int, int | None]:
    allowed = {"page_size", "cursor"}
    unknown = set(request.query_params) - allowed
    if unknown:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [{"code": "unknown_field", "message": "未知参数。"}]
                    for field in sorted(unknown)
                }
            },
        )
    for field in allowed:
        if len(request.query_params.getlist(field)) > 1:
            raise _invalid_parameter(
                field=field,
                code="multiple_values",
                message="参数只能提供一次。",
            )
    raw_page_size = request.query_params.get("page_size", "50")
    try:
        page_size = int(raw_page_size)
    except (TypeError, ValueError):
        raise _invalid_parameter(
            field="page_size",
            code="invalid_integer",
            message="分页大小必须是整数。",
        ) from None
    if not 1 <= page_size <= 100:
        raise _invalid_parameter(
            field="page_size",
            code="out_of_range",
            message="分页大小必须在 1 到 100 之间。",
        )
    if str(page_size) != raw_page_size:
        raise _invalid_parameter(
            field="page_size",
            code="invalid_integer",
            message="分页大小必须是 canonical 正整数字符串。",
        )
    raw_cursor = request.query_params.get("cursor")
    return page_size, _decode_cursor(raw_cursor) if raw_cursor is not None else None


def _paginate_accounts(*, request, accounts):
    page_size, after_id = _pagination_parameters(request)
    remaining = (
        tuple(account for account in accounts if account.account_id > after_id)
        if after_id is not None
        else accounts
    )
    page = remaining[:page_size]
    next_link = None
    if len(remaining) > page_size:
        query = urlencode(
            {
                "page_size": page_size,
                "cursor": _encode_cursor(page[-1].account_id),
            }
        )
        next_link = f"{request.path}?{query}"
    return page, page_size, next_link


class AccountCollectionView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="accounts_list", parameters=pagination_parameters(default_page_size=50), responses={200: AccountListEnvelopeSerializer, **error_responses(400, 401, 403, 500)})
    def get(self, request):
        accounts = list_accounts(actor_account_id=_actor_id(request))
        page, page_size, next_link = _paginate_accounts(
            request=request,
            accounts=accounts,
        )
        return Response(
            {
                "data": [serialize_account(account) for account in page],
                "meta": {"page_size": page_size},
                "links": {"next": next_link},
            }
        )

    @extend_schema(operation_id="accounts_create", request=CreateAccountSerializer, responses={201: AccountEnvelopeSerializer, **error_responses(400, 401, 403, 409, 415, 500)})
    def post(self, request):
        data = self.validate(CreateAccountSerializer(data=request.data))
        account = create_account(
            actor_account_id=_actor_id(request),
            mobile=data["mobile"],
            password=data["password"],
            role_codes=data["role_codes"],
            status=data["status"],
        )
        result = account_detail(
            actor_account_id=_actor_id(request),
            account_id=account.id,
        )
        return Response(
            {"data": serialize_account(result)},
            status=status.HTTP_201_CREATED,
        )


class AccountDetailView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="accounts_retrieve", parameters=[id_parameter("account_id")], responses={200: AccountEnvelopeSerializer, **error_responses(400, 401, 403, 404, 500)})
    def get(self, request, account_id: int):
        account = account_detail(
            actor_account_id=_actor_id(request),
            account_id=account_id,
        )
        if request.query_params:
            field = sorted(request.query_params)[0]
            raise _invalid_parameter(
                field=field,
                code="unknown_field",
                message="未知参数。",
            )
        return Response({"data": serialize_account(account)})

    @extend_schema(operation_id="accounts_update", parameters=[id_parameter("account_id")], request=UpdateAccountSerializer, responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def patch(self, request, account_id: int):
        data = self.validate(UpdateAccountSerializer(data=request.data))
        set_account_status(
            actor_account_id=_actor_id(request),
            account_id=account_id,
            status=data["status"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class AccountRoleView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="account_roles_create", parameters=[id_parameter("account_id")], request=None, responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def post(self, request, account_id: int, role: str):
        self.validate_empty_body(request)
        add_account_role(
            actor_account_id=_actor_id(request),
            account_id=account_id,
            role_code=role,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(operation_id="account_roles_destroy", parameters=[id_parameter("account_id")], request=None, responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def delete(self, request, account_id: int, role: str):
        self.validate_empty_body(request)
        remove_account_role(
            actor_account_id=_actor_id(request),
            account_id=account_id,
            role_code=role,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def validate_empty_body(request) -> None:
        if not isinstance(request.data, Mapping) or request.data:
            raise ValidationError(
                code="invalid_request",
                details={},
            )
