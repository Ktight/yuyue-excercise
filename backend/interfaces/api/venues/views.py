from urllib.parse import urlencode

from django.core import signing
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from application.commands.venues import create_venue, set_venue_status, update_venue
from application.errors import ValidationError
from application.queries.venues import get_venue, list_venues
from interfaces.api.auth.views import ApplicationAPIView

from .serializers import (
    VenueCreateSerializer,
    VenueListQuerySerializer,
    VenuePatchSerializer,
    serialize_venue,
)
from interfaces.api.schema import VenueEnvelopeSerializer, VenueListEnvelopeSerializer, error_responses, id_parameter, pagination_parameters


CURSOR_SALT = "venues-list-v1"


def _decode_cursor(token: str | None) -> int | None:
    if token is None:
        return None
    try:
        payload = signing.loads(token, salt=CURSOR_SALT)
    except (signing.BadSignature, TypeError, ValueError):
        raise ValidationError(
            code="invalid_request",
            details={"fields": {"cursor": [{"code": "invalid_cursor", "message": "游标无效。"}]}},
        ) from None
    if (
        not isinstance(payload, dict)
        or type(payload.get("after_id")) is not int
        or payload["after_id"] < 1
        or signing.dumps(payload, salt=CURSOR_SALT, compress=True) != token
    ):
        raise ValidationError(
            code="invalid_request",
            details={"fields": {"cursor": [{"code": "invalid_cursor", "message": "游标无效。"}]}},
        )
    return payload["after_id"]


def _next_link(request, *, page_size: int, after_id: int | None) -> str | None:
    if after_id is None:
        return None
    cursor = signing.dumps({"after_id": after_id}, salt=CURSOR_SALT, compress=True)
    return f"{request.path}?{urlencode({'page_size': page_size, 'cursor': cursor})}"


def _query_data(view, request) -> dict:
    repeated = [key for key, values in request.query_params.lists() if len(values) != 1]
    if repeated:
        raise ValidationError(
            code="invalid_request",
            details={"fields": {key: [{"code": "duplicate_parameter", "message": "查询参数不可重复。"}] for key in sorted(repeated)}},
        )
    data = view.validate(VenueListQuerySerializer(data=request.query_params))
    if "page_size" in request.query_params:
        raw_page_size = request.query_params["page_size"]
        if str(data["page_size"]) != raw_page_size:
            raise ValidationError(
                code="invalid_request",
                details={"fields": {"page_size": [{"code": "invalid_integer", "message": "分页大小必须是 canonical 正整数字符串。"}]}},
            )
    return data


def _reject_query_params(request) -> None:
    if request.query_params:
        raise ValidationError(
            code="invalid_request",
            details={
                "fields": {
                    field: [
                        {"code": "unknown_parameter", "message": "未知查询参数。"}
                    ]
                    for field in sorted(request.query_params)
                }
            },
        )


class VenueAPIView(ApplicationAPIView):
    permission_classes = [IsAuthenticated]


class VenueListView(VenueAPIView):
    @extend_schema(operation_id="venues_list", parameters=pagination_parameters(default_page_size=20), responses={200: VenueListEnvelopeSerializer, **error_responses(400, 401, 500)})
    def get(self, request):
        data = _query_data(self, request)
        after_id = _decode_cursor(data.get("cursor"))
        visible = list_venues(actor_account_id=request.user.id)
        candidates = [venue for venue in visible if after_id is None or venue.id > after_id]
        page_size = data["page_size"]
        page = candidates[:page_size]
        has_more = len(candidates) > page_size
        next_after_id = page[-1].id if page and has_more else None
        return Response(
            {
                "data": [serialize_venue(venue) for venue in page],
                "meta": {"page_size": page_size},
                "links": {"next": _next_link(request, page_size=page_size, after_id=next_after_id)},
            }
        )

    @extend_schema(operation_id="venues_create", request=VenueCreateSerializer, responses={201: VenueEnvelopeSerializer, **error_responses(400, 401, 403, 409, 415, 500)})
    def post(self, request):
        _reject_query_params(request)
        data = self.validate(VenueCreateSerializer(data=request.data))
        venue = create_venue(actor_account_id=request.user.id, **data)
        return Response({"data": serialize_venue(venue)}, status=status.HTTP_201_CREATED)


class VenueDetailView(VenueAPIView):
    @extend_schema(operation_id="venues_retrieve", parameters=[id_parameter("venue_id")], responses={200: VenueEnvelopeSerializer, **error_responses(400, 401, 404, 500)})
    def get(self, request, venue_id: int):
        venue = get_venue(actor_account_id=request.user.id, venue_id=venue_id)
        _reject_query_params(request)
        return Response({"data": serialize_venue(venue)})

    @extend_schema(operation_id="venues_update", parameters=[id_parameter("venue_id")], request=VenuePatchSerializer, responses={200: VenueEnvelopeSerializer, **error_responses(400, 401, 403, 404, 409, 415, 500)})
    def patch(self, request, venue_id: int):
        get_venue(actor_account_id=request.user.id, venue_id=venue_id)
        _reject_query_params(request)
        data = self.validate(VenuePatchSerializer(data=request.data))
        if "status" in data:
            venue = set_venue_status(
                actor_account_id=request.user.id,
                venue_id=venue_id,
                status=data["status"],
            )
        else:
            venue = update_venue(
                actor_account_id=request.user.id,
                venue_id=venue_id,
                **data,
            )
        return Response({"data": serialize_venue(venue)})
