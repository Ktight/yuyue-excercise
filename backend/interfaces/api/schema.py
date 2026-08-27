"""Shared OpenAPI components for the real backend V1 HTTP contract."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema_field
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import serializers


class CsrfSessionAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "interfaces.api.auth.views.CsrfEnforcedSessionAuthentication"
    name = "csrfCookieAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": "sessionid"}


class ErrorItemSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()


class ErrorBodySerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()
    details = serializers.DictField()
    request_id = serializers.CharField()


class ErrorEnvelopeSerializer(serializers.Serializer):
    error = ErrorBodySerializer()


class IdentityAccountSerializer(serializers.Serializer):
    id = serializers.CharField()
    login = serializers.CharField()


class IdentitySerializer(serializers.Serializer):
    account = IdentityAccountSerializer()
    roles = serializers.ListField(child=serializers.CharField())
    coach_profile_id = serializers.CharField(allow_null=True)
    member_profile_id = serializers.CharField(allow_null=True)


class IdentityEnvelopeSerializer(serializers.Serializer):
    data = IdentitySerializer()


class AccountSerializer(serializers.Serializer):
    id = serializers.CharField()
    mobile = serializers.CharField()
    status = serializers.ChoiceField(choices=("active", "disabled"))
    roles = serializers.ListField(child=serializers.CharField())
    coach_profile_id = serializers.CharField(allow_null=True)
    member_profile_id = serializers.CharField(allow_null=True)


class CoachSerializer(serializers.Serializer):
    id = serializers.CharField()
    account_id = serializers.CharField(allow_null=True)
    name = serializers.CharField()
    avatar = serializers.CharField()
    contact = serializers.CharField()
    bio = serializers.CharField()
    status = serializers.ChoiceField(choices=("active", "disabled"))


class MemberSerializer(serializers.Serializer):
    id = serializers.CharField()
    account_id = serializers.CharField(allow_null=True)
    current_coach_id = serializers.CharField(allow_null=True)
    name = serializers.CharField()
    avatar = serializers.CharField()
    contact = serializers.CharField()
    training_goal = serializers.CharField()
    current_condition = serializers.CharField()
    precautions = serializers.CharField()
    status = serializers.ChoiceField(choices=("active", "disabled"))


class VenueSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    image = serializers.CharField()
    address = serializers.CharField()
    location_info = serializers.CharField()
    contact = serializers.CharField()
    status = serializers.ChoiceField(choices=("active", "disabled"))


class AccountEnvelopeSerializer(serializers.Serializer):
    data = AccountSerializer()


class CoachEnvelopeSerializer(serializers.Serializer):
    data = CoachSerializer()


class MemberEnvelopeSerializer(serializers.Serializer):
    data = MemberSerializer()


class VenueEnvelopeSerializer(serializers.Serializer):
    data = VenueSerializer()


class PaginationMetaSerializer(serializers.Serializer):
    page_size = serializers.IntegerField()


class PaginationLinksSerializer(serializers.Serializer):
    next = serializers.CharField(allow_null=True)


@extend_schema_field({
    "type": "string",
    "format": "date-time",
    "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$",
    "description": "UTC RFC3339 timestamp using the canonical Z suffix.",
})
class UtcDateTimeField(serializers.DateTimeField):
    pass


class MediaStorageUnavailableBodySerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=("media_storage_unavailable",))
    message = serializers.CharField()
    details = serializers.DictField()
    request_id = serializers.CharField()


class MediaStorageUnavailableEnvelopeSerializer(serializers.Serializer):
    error = MediaStorageUnavailableBodySerializer()


def list_envelope(name: str, item_serializer: type[serializers.Serializer]):
    return type(
        name,
        (serializers.Serializer,),
        {
            "data": item_serializer(many=True),
            "meta": PaginationMetaSerializer(),
            "links": PaginationLinksSerializer(),
        },
    )


AccountListEnvelopeSerializer = list_envelope("AccountListEnvelopeSerializer", AccountSerializer)
CoachListEnvelopeSerializer = list_envelope("CoachListEnvelopeSerializer", CoachSerializer)
MemberListEnvelopeSerializer = list_envelope("MemberListEnvelopeSerializer", MemberSerializer)
VenueListEnvelopeSerializer = list_envelope("VenueListEnvelopeSerializer", VenueSerializer)

NO_CONTENT = OpenApiResponse(response=None)


def error_responses(*status_codes: int) -> dict[int, OpenApiResponse]:
    return {
        code: OpenApiResponse(response=ErrorEnvelopeSerializer)
        for code in status_codes
    }


def pagination_parameters(*, default_page_size: int) -> list[OpenApiParameter]:
    return [
        OpenApiParameter(
            "page_size",
            {
                "type": "integer",
                "minimum": 1,
                "maximum": 100,
                "default": default_page_size,
            },
            OpenApiParameter.QUERY,
            description=(
                "Canonical base-10 integer text in the inclusive range 1..100; "
                "leading zeroes and signs are rejected with HTTP 400."
            ),
        ),
        OpenApiParameter(
            "cursor",
            OpenApiTypes.STR,
            OpenApiParameter.QUERY,
            description=(
                "Opaque, canonical, application-signed continuation token returned "
                "by links.next. Forged, modified, padded, or non-canonical values "
                "are rejected with HTTP 400."
            ),
        ),
    ]


def id_parameter(name: str) -> OpenApiParameter:
    return OpenApiParameter(
        name,
        OpenApiTypes.STR,
        OpenApiParameter.PATH,
        pattern=r"^[1-9][0-9]*$",
    )


def authorization_contract(
    *, roles: tuple[str, ...], scope: str, hides_parent: bool = False,
    action: str | None = None, state_conflicts: bool = False,
    action_before_parent: bool = False,
) -> dict[str, dict[str, object]]:
    """Machine-readable authorization semantics shared by public operations."""
    order = ["401_authentication_required"]
    if action_before_parent and action is not None:
        order.append("403_action_not_permitted")
    if hides_parent:
        order.append("404_parent_or_resource_out_of_scope")
    if not action_before_parent and action is not None:
        order.append("403_action_not_permitted")
    if state_conflicts:
        order.append("409_business_state_conflict")
    contract: dict[str, object] = {
        "roles": list(roles),
        "scope": scope,
        "decision_order": order,
    }
    if hides_parent:
        contract["out_of_scope"] = (
            "404_not_found_after_action_permission" if action_before_parent
            else "404_not_found_before_action_permission"
        )
    if action is not None:
        contract["action"] = action
    return {"x-authorization": contract}


def postprocess_strict_request_objects(result, generator, request, public):
    """Document the adapters' exact request and response DTO objects."""
    for name, component in result.get("components", {}).get("schemas", {}).items():
        if component.get("type") == "object":
            component["additionalProperties"] = False
    return result
