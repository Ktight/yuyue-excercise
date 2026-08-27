import pytest
from urllib.parse import parse_qs, urlparse
from django.urls import get_resolver
from drf_spectacular.generators import SchemaGenerator
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.venues.models import Venue


CORE_OPERATIONS = {
    "/api/v1/auth/session": {"get", "post", "delete"},
    "/api/v1/auth/credentials": {"patch"},
    "/api/v1/accounts/": {"get", "post"},
    "/api/v1/accounts/{account_id}": {"get", "patch"},
    "/api/v1/accounts/{account_id}/roles/{role}": {"post", "delete"},
    "/api/v1/coaches": {"get", "post"},
    "/api/v1/coaches/{coach_id}": {"get", "patch", "delete"},
    "/api/v1/coaches/{coach_id}/credentials": {"patch"},
    "/api/v1/members": {"get", "post"},
    "/api/v1/members/{member_id}": {"get", "patch", "delete"},
    "/api/v1/members/{member_id}/training-profile": {"patch"},
    "/api/v1/members/{member_id}/coach-assignment": {"put", "delete"},
    "/api/v1/venues": {"get", "post"},
    "/api/v1/venues/{venue_id}": {"get", "patch"},
}

EXPECTED_STATUSES = {
    ("/api/v1/auth/session", "get"): {200, 401, 500},
    ("/api/v1/auth/session", "post"): {200, 400, 401, 403, 415, 500},
    ("/api/v1/auth/session", "delete"): {204, 403, 500},
    ("/api/v1/auth/credentials", "patch"): {200, 400, 401, 403, 415, 500},
    ("/api/v1/accounts/", "get"): {200, 400, 401, 403, 500},
    ("/api/v1/accounts/", "post"): {201, 400, 401, 403, 409, 415, 500},
    ("/api/v1/accounts/{account_id}", "get"): {200, 400, 401, 403, 404, 500},
    ("/api/v1/accounts/{account_id}", "patch"): {204, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/accounts/{account_id}/roles/{role}", "post"): {204, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/accounts/{account_id}/roles/{role}", "delete"): {204, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/coaches", "get"): {200, 400, 401, 403, 500},
    ("/api/v1/coaches", "post"): {201, 400, 401, 403, 409, 415, 500},
    ("/api/v1/coaches/{coach_id}", "get"): {200, 400, 401, 403, 404, 500},
    ("/api/v1/coaches/{coach_id}", "patch"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/coaches/{coach_id}", "delete"): {204, 400, 401, 403, 404, 409, 500},
    ("/api/v1/coaches/{coach_id}/credentials", "patch"): {204, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/members", "get"): {200, 400, 401, 403, 500},
    ("/api/v1/members", "post"): {201, 400, 401, 403, 409, 415, 500},
    ("/api/v1/members/{member_id}", "get"): {200, 400, 401, 403, 404, 500},
    ("/api/v1/members/{member_id}", "patch"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/members/{member_id}", "delete"): {204, 400, 401, 403, 404, 409, 500},
    ("/api/v1/members/{member_id}/training-profile", "patch"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/members/{member_id}/coach-assignment", "put"): {200, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/members/{member_id}/coach-assignment", "delete"): {204, 400, 401, 403, 404, 409, 415, 500},
    ("/api/v1/venues", "get"): {200, 400, 401, 500},
    ("/api/v1/venues", "post"): {201, 400, 401, 403, 409, 415, 500},
    ("/api/v1/venues/{venue_id}", "get"): {200, 400, 401, 404, 500},
    ("/api/v1/venues/{venue_id}", "patch"): {200, 400, 401, 403, 404, 409, 415, 500},
}

WRITE_SCHEMAS = {
    ("/api/v1/auth/session", "post"): ({"login", "password"}, {"login", "password"}),
    ("/api/v1/auth/credentials", "patch"): ({"current_password", "new_password"}, {"current_password", "new_password"}),
    ("/api/v1/accounts/", "post"): ({"mobile", "password", "role_codes", "status"}, {"mobile", "password", "role_codes"}),
    ("/api/v1/accounts/{account_id}", "patch"): ({"status"}, {"status"}),
    ("/api/v1/coaches", "post"): ({"name", "mobile", "password", "avatar", "contact", "bio"}, {"name", "mobile", "password"}),
    ("/api/v1/coaches/{coach_id}", "patch"): ({"name", "avatar", "contact", "bio", "status", "account_id"}, set()),
    ("/api/v1/coaches/{coach_id}/credentials", "patch"): ({"password"}, {"password"}),
    ("/api/v1/members", "post"): ({"name", "avatar", "contact", "training_goal", "current_condition", "precautions"}, {"name"}),
    ("/api/v1/members/{member_id}", "patch"): ({"name", "avatar", "contact", "status", "account_id"}, set()),
    ("/api/v1/members/{member_id}/training-profile", "patch"): ({"training_goal", "current_condition", "precautions"}, set()),
    ("/api/v1/members/{member_id}/coach-assignment", "put"): ({"coach_id"}, {"coach_id"}),
    ("/api/v1/venues", "post"): ({"name", "image", "address", "location_info", "contact"}, {"name", "address"}),
    ("/api/v1/venues/{venue_id}", "patch"): ({"name", "image", "address", "location_info", "contact", "status"}, set()),
}


def generated_schema() -> dict:
    return SchemaGenerator(patterns=get_resolver().url_patterns).get_schema(request=None, public=True)


def resolve_component(schema: dict, value: dict) -> dict:
    if "$ref" not in value:
        return value
    return schema["components"]["schemas"][value["$ref"].rsplit("/", 1)[-1]]


def test_core_paths_methods_and_status_codes_are_exact() -> None:
    schema = generated_schema()
    for path, methods in CORE_OPERATIONS.items():
        assert path in schema["paths"]
        assert {method for method in schema["paths"][path] if method != "parameters"} == methods
    for (path, method), expected in EXPECTED_STATUSES.items():
        assert {int(code) for code in schema["paths"][path][method]["responses"]} == expected
    operation_ids = [schema["paths"][path][method]["operationId"] for path, methods in CORE_OPERATIONS.items() for method in methods]
    assert len(operation_ids) == len(set(operation_ids))


def test_all_business_and_identity_ids_are_schema_strings() -> None:
    components = generated_schema()["components"]["schemas"]
    for component in ("Account", "Coach", "Member", "Venue"):
        assert components[component]["properties"]["id"]["type"] == "string"
    assert components["IdentityAccount"]["properties"]["id"]["type"] == "string"
    assert components["Identity"]["properties"]["coach_profile_id"]["type"] == "string"
    assert components["Identity"]["properties"]["member_profile_id"]["type"] == "string"


@pytest.mark.django_db
def test_real_identity_http_payload_returns_string_ids() -> None:
    account = UserAccount.objects.create_user(mobile="13800004500", password="test-password")
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    coach = Coach.objects.create(account=account, name="契约教练")
    member = Member.objects.create(account=account, name="契约会员")
    client = APIClient()
    client.force_login(account)

    payload = client.get("/api/v1/auth/session").json()["data"]

    assert payload["account"]["id"] == str(account.id)
    assert payload["coach_profile_id"] == str(coach.id)
    assert payload["member_profile_id"] == str(member.id)


def test_every_write_operation_has_exact_strict_object_or_no_body() -> None:
    schema = generated_schema()
    for (path, method), (fields, required) in WRITE_SCHEMAS.items():
        operation = schema["paths"][path][method]
        request_schema = resolve_component(schema, operation["requestBody"]["content"]["application/json"]["schema"])
        assert request_schema["type"] == "object"
        assert set(request_schema["properties"]) == fields
        assert set(request_schema.get("required", [])) == required
        assert request_schema["additionalProperties"] is False
    for path, method in (
        ("/api/v1/auth/session", "delete"),
        ("/api/v1/accounts/{account_id}/roles/{role}", "post"),
        ("/api/v1/accounts/{account_id}/roles/{role}", "delete"),
        ("/api/v1/coaches/{coach_id}", "delete"),
        ("/api/v1/members/{member_id}", "delete"),
        ("/api/v1/members/{member_id}/coach-assignment", "delete"),
    ):
        assert "requestBody" not in schema["paths"][path][method]


def test_list_pagination_contracts_are_precise_and_signed() -> None:
    schema = generated_schema()
    for path, default in (
        ("/api/v1/accounts/", 50),
        ("/api/v1/coaches", 50),
        ("/api/v1/members", 50),
        ("/api/v1/venues", 20),
    ):
        parameters = {item["name"]: item for item in schema["paths"][path]["get"]["parameters"]}
        assert parameters["page_size"]["schema"] == {"type": "integer", "minimum": 1, "maximum": 100, "default": default}
        assert "Canonical base-10" in parameters["page_size"]["description"]
        assert "application-signed" in parameters["cursor"]["description"]
        assert "HTTP 400" in parameters["cursor"]["description"]


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/api/v1/accounts/", "/api/v1/coaches", "/api/v1/members", "/api/v1/venues"])
def test_real_lists_reject_noncanonical_page_size_with_stable_400(path: str) -> None:
    owner = UserAccount.objects.create_user(mobile="13800004501", password="test-password")
    AccountRole.objects.create(account=owner, role=Role.objects.get(code=Role.Code.OWNER))
    client = APIClient()
    client.force_login(owner)

    response = client.get(f"{path}?page_size=01")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["page_size"][0]["code"] == "invalid_integer"


@pytest.mark.django_db
def test_real_list_cursors_are_signed_and_tampering_is_stable_400() -> None:
    owner = UserAccount.objects.create_user(mobile="13800004502", password="test-password")
    AccountRole.objects.create(account=owner, role=Role.objects.get(code=Role.Code.OWNER))
    for index in range(2):
        target = UserAccount.objects.create_user(mobile=f"1380000451{index}", password="test-password")
        AccountRole.objects.create(account=target, role=Role.objects.get(code=Role.Code.COACH))
        Coach.objects.create(name=f"教练{index}")
        Member.objects.create(name=f"会员{index}")
        Venue.objects.create(
            name=f"场馆{index}",
            address="地址",
            status=Venue.Status.ACTIVE,
        )
    client = APIClient()
    client.force_login(owner)

    for path in ("/api/v1/accounts/", "/api/v1/coaches", "/api/v1/members", "/api/v1/venues"):
        first = client.get(f"{path}?page_size=1")
        cursor = parse_qs(urlparse(first.json()["links"]["next"]).query)["cursor"][0]
        replacement = "A" if cursor[-1] != "A" else "B"
        for invalid in (cursor[:-1] + replacement, cursor + "="):
            response = client.get(f"{path}?page_size=1&cursor={invalid}")
            assert response.status_code == 400
            assert response.json()["error"]["code"] == "invalid_request"
            assert response.json()["error"]["details"]["fields"]["cursor"][0]["code"] == "invalid_cursor"


def test_error_and_session_security_contracts_are_explicit() -> None:
    schema = generated_schema()
    error = schema["components"]["schemas"]["ErrorEnvelope"]
    error_body = resolve_component(schema, error["properties"]["error"])
    assert set(error_body["properties"]) == {"code", "message", "details", "request_id"}
    assert schema["components"]["securitySchemes"]["cookieAuth"] == {"type": "apiKey", "in": "cookie", "name": "sessionid"}
    assert schema["components"]["securitySchemes"]["csrfCookieAuth"] == {"type": "apiKey", "in": "cookie", "name": "sessionid"}
    assert "X-CSRFToken" in schema["info"]["description"]


def test_schema_generation_does_not_publish_a_schema_http_route() -> None:
    routes = set(generated_schema()["paths"])
    assert not any("schema" in route.lower() or "docs" in route.lower() for route in routes)
