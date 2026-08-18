from collections.abc import Mapping
from urllib.parse import urlencode

from django.core import signing
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from application.commands.accounts import (
    bind_coach_profile,
    bind_member_profile,
    unbind_coach_profile,
    unbind_member_profile,
)
from application.commands.people import (
    assign_current_coach,
    create_coach,
    create_member,
    delete_coach,
    delete_member,
    reset_coach_password,
    set_coach_status,
    set_member_status,
    unassign_current_coach,
    update_coach,
    update_member_personal,
    update_member_training,
)
from application.errors import ValidationError
from application.queries.people import (
    get_coach,
    get_member,
    list_coaches,
    list_members,
)
from interfaces.api.auth.views import ApplicationAPIView

from .serializers import (
    CoachAssignmentSerializer,
    CoachCreateSerializer,
    CoachCredentialsSerializer,
    CoachPatchSerializer,
    MemberCreateSerializer,
    MemberPatchSerializer,
    TrainingProfilePatchSerializer,
    serialize_coach,
    serialize_member,
)
from interfaces.api.schema import NO_CONTENT, CoachEnvelopeSerializer, CoachListEnvelopeSerializer, MemberEnvelopeSerializer, MemberListEnvelopeSerializer, error_responses, id_parameter, pagination_parameters


def _invalid_parameter(*, field: str, code: str, message: str) -> ValidationError:
    return ValidationError(
        code="invalid_request",
        details={"fields": {field: [{"code": code, "message": message}]}},
    )


CURSOR_SALT = "people-list-v1"


def _encode_cursor(item_id: int) -> str:
    return signing.dumps({"after_id": item_id}, salt=CURSOR_SALT, compress=True)


def _decode_cursor(cursor: str) -> int:
    try:
        payload = signing.loads(cursor, salt=CURSOR_SALT)
    except (signing.BadSignature, TypeError, ValueError):
        raise _invalid_parameter(
            field="cursor", code="invalid_cursor", message="游标无效。"
        ) from None
    if (
        not isinstance(payload, dict)
        or type(payload.get("after_id")) is not int
        or payload["after_id"] <= 0
        or _encode_cursor(payload["after_id"]) != cursor
    ):
        raise _invalid_parameter(
            field="cursor", code="invalid_cursor", message="游标无效。"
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


def _list_response(*, request, items, serializer) -> Response:
    page_size, after_id = _pagination_parameters(request)
    remaining = (
        tuple(item for item in items if item.id > after_id)
        if after_id is not None
        else items
    )
    page = remaining[:page_size]
    next_link = None
    if len(remaining) > page_size:
        query = urlencode(
            {
                "page_size": page_size,
                "cursor": _encode_cursor(page[-1].id),
            }
        )
        next_link = f"{request.path}?{query}"
    return Response(
        {
            "data": [serializer(item) for item in page],
            "meta": {"page_size": page_size},
            "links": {"next": next_link},
        }
    )


def _reject_query_params(request) -> None:
    if request.query_params:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [
                        {"code": "unknown_field", "message": "未知参数。"}
                    ]
                    for field in sorted(request.query_params)
                }
            },
        )


def _reject_multi_command_patch(data: dict, *, ordinary_fields: set[str]) -> None:
    categories = sum(
        (
            bool(set(data) & ordinary_fields),
            "status" in data,
            "account_id" in data,
        )
    )
    if categories > 1:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    "non_field_errors": [
                        {
                            "code": "multiple_commands_required",
                            "message": "这些字段无法在一个原子操作中同时修改。",
                        }
                    ]
                }
            },
        )


class PeopleAPIView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]


class CoachListView(PeopleAPIView):
    @extend_schema(operation_id="coaches_list", parameters=pagination_parameters(default_page_size=50), responses={200: CoachListEnvelopeSerializer, **error_responses(400, 401, 403, 500)})
    def get(self, request):
        coaches = list_coaches(actor_account_id=request.user.id)
        return _list_response(
            request=request,
            items=coaches,
            serializer=serialize_coach,
        )

    @extend_schema(operation_id="coaches_create", request=CoachCreateSerializer, responses={201: CoachEnvelopeSerializer, **error_responses(400, 401, 403, 409, 415, 500)})
    def post(self, request):
        data = self.validate(CoachCreateSerializer(data=request.data))
        coach = create_coach(actor_account_id=request.user.id, **data)
        return Response({"data": serialize_coach(coach)}, status=status.HTTP_201_CREATED)


class CoachDetailView(PeopleAPIView):
    @extend_schema(operation_id="coaches_retrieve", parameters=[id_parameter("coach_id")], responses={200: CoachEnvelopeSerializer, **error_responses(400, 401, 403, 404, 500)})
    def get(self, request, coach_id: int):
        coach = get_coach(actor_account_id=request.user.id, coach_id=coach_id)
        _reject_query_params(request)
        return Response({"data": serialize_coach(coach)})

    @extend_schema(operation_id="coaches_update", parameters=[id_parameter("coach_id")], request=CoachPatchSerializer, responses={200: CoachEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def patch(self, request, coach_id: int):
        current = get_coach(actor_account_id=request.user.id, coach_id=coach_id)
        _reject_query_params(request)
        data = self.validate(CoachPatchSerializer(data=request.data))
        _reject_multi_command_patch(
            data,
            ordinary_fields={"name", "avatar", "contact", "bio"},
        )
        if "account_id" in data:
            requested = data["account_id"]
            if current.account_id is not None and requested not in (None, current.account_id):
                raise ValidationError(
                    code="invalid_request",
                    details={"fields": {"account_id": [{"code": "rebind_requires_unbind", "message": "更换绑定前必须先解绑。"}]}},
                )
            if requested is None:
                if current.account_id is None:
                    raise ValidationError(code="invalid_request", details={"fields": {"account_id": [{"code": "not_bound", "message": "档案当前未绑定账号。"}]}})
                unbind_coach_profile(actor_account_id=request.user.id, account_id=current.account_id, profile_id=coach_id)
            else:
                bind_coach_profile(actor_account_id=request.user.id, account_id=requested, profile_id=coach_id)
        elif "status" in data:
            set_coach_status(actor_account_id=request.user.id, coach_id=coach_id, status=data["status"])
        else:
            update_coach(actor_account_id=request.user.id, coach_id=coach_id, **data)
        return Response({"data": serialize_coach(get_coach(actor_account_id=request.user.id, coach_id=coach_id))})

    @extend_schema(
        operation_id="coaches_destroy",
        parameters=[id_parameter("coach_id")],
        request=None,
        responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 500)},
    )
    def delete(self, request, coach_id: int):
        _reject_query_params(request)
        delete_coach(actor_account_id=request.user.id, coach_id=coach_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CoachCredentialsView(PeopleAPIView):
    @extend_schema(
        operation_id="coach_credentials_update",
        parameters=[id_parameter("coach_id")],
        request=CoachCredentialsSerializer,
        responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 415, 500)},
    )
    def patch(self, request, coach_id: int):
        _reject_query_params(request)
        data = self.validate(CoachCredentialsSerializer(data=request.data))
        reset_coach_password(
            actor_account_id=request.user.id,
            coach_id=coach_id,
            password=data["password"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberListView(PeopleAPIView):
    @extend_schema(operation_id="members_list", parameters=pagination_parameters(default_page_size=50), responses={200: MemberListEnvelopeSerializer, **error_responses(400, 401, 403, 500)})
    def get(self, request):
        members = list_members(actor_account_id=request.user.id)
        return _list_response(
            request=request,
            items=members,
            serializer=serialize_member,
        )

    @extend_schema(operation_id="members_create", request=MemberCreateSerializer, responses={201: MemberEnvelopeSerializer, **error_responses(400, 401, 403, 409, 415, 500)})
    def post(self, request):
        data = self.validate(MemberCreateSerializer(data=request.data))
        member = create_member(actor_account_id=request.user.id, **data)
        return Response({"data": serialize_member(member)}, status=status.HTTP_201_CREATED)


class MemberDetailView(PeopleAPIView):
    @extend_schema(operation_id="members_retrieve", parameters=[id_parameter("member_id")], responses={200: MemberEnvelopeSerializer, **error_responses(400, 401, 403, 404, 500)})
    def get(self, request, member_id: int):
        member = get_member(actor_account_id=request.user.id, member_id=member_id)
        _reject_query_params(request)
        return Response({"data": serialize_member(member)})

    @extend_schema(operation_id="members_update", parameters=[id_parameter("member_id")], request=MemberPatchSerializer, responses={200: MemberEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def patch(self, request, member_id: int):
        current = get_member(actor_account_id=request.user.id, member_id=member_id)
        _reject_query_params(request)
        data = self.validate(MemberPatchSerializer(data=request.data))
        _reject_multi_command_patch(
            data,
            ordinary_fields={"name", "avatar", "contact"},
        )
        if "account_id" in data:
            requested = data["account_id"]
            if current.account_id is not None and requested not in (None, current.account_id):
                raise ValidationError(code="invalid_request", details={"fields": {"account_id": [{"code": "rebind_requires_unbind", "message": "更换绑定前必须先解绑。"}]}})
            if requested is None:
                if current.account_id is None:
                    raise ValidationError(code="invalid_request", details={"fields": {"account_id": [{"code": "not_bound", "message": "档案当前未绑定账号。"}]}})
                unbind_member_profile(actor_account_id=request.user.id, account_id=current.account_id, profile_id=member_id)
            else:
                bind_member_profile(actor_account_id=request.user.id, account_id=requested, profile_id=member_id)
        elif "status" in data:
            set_member_status(actor_account_id=request.user.id, member_id=member_id, status=data["status"])
        else:
            update_member_personal(actor_account_id=request.user.id, member_id=member_id, **data)
        return Response({"data": serialize_member(get_member(actor_account_id=request.user.id, member_id=member_id))})

    @extend_schema(
        operation_id="members_destroy",
        parameters=[id_parameter("member_id")],
        request=None,
        responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 500)},
    )
    def delete(self, request, member_id: int):
        _reject_query_params(request)
        delete_member(actor_account_id=request.user.id, member_id=member_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberTrainingProfileView(PeopleAPIView):
    @extend_schema(operation_id="member_training_profile_update", parameters=[id_parameter("member_id")], request=TrainingProfilePatchSerializer, responses={200: MemberEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def patch(self, request, member_id: int):
        get_member(actor_account_id=request.user.id, member_id=member_id)
        _reject_query_params(request)
        data = self.validate(TrainingProfilePatchSerializer(data=request.data))
        member = update_member_training(actor_account_id=request.user.id, member_id=member_id, **data)
        return Response({"data": serialize_member(member)})


class CoachAssignmentView(PeopleAPIView):
    @extend_schema(operation_id="member_coach_assignment_update", parameters=[id_parameter("member_id")], request=CoachAssignmentSerializer, responses={200: MemberEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def put(self, request, member_id: int):
        get_member(actor_account_id=request.user.id, member_id=member_id)
        _reject_query_params(request)
        data = self.validate(CoachAssignmentSerializer(data=request.data))
        member = assign_current_coach(actor_account_id=request.user.id, member_id=member_id, coach_id=data["coach_id"])
        return Response({"data": serialize_member(member)})

    @extend_schema(operation_id="member_coach_assignment_destroy", parameters=[id_parameter("member_id")], request=None, responses={204: NO_CONTENT, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def delete(self, request, member_id: int):
        get_member(actor_account_id=request.user.id, member_id=member_id)
        _reject_query_params(request)
        if not isinstance(request.data, Mapping) or request.data:
            raise ValidationError(code="invalid_request", details={})
        unassign_current_coach(actor_account_id=request.user.id, member_id=member_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
