import pytest
from django.urls import include, path
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount


urlpatterns = [
    path("api/v1/auth/", include("interfaces.api.auth.urls")),
    path("api/v1/accounts/", include("interfaces.api.accounts.urls")),
]

pytestmark = [pytest.mark.django_db, pytest.mark.urls(__name__)]


def account_with_roles(*, mobile: str, roles: tuple[str, ...]) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="old-password",
    )
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def authenticated_client(account: UserAccount) -> APIClient:
    client = APIClient()
    client.force_login(account)
    return client


def test_owner_lists_creates_and_reads_accounts() -> None:
    owner = account_with_roles(mobile="13800000500", roles=(Role.Code.OWNER,))
    client = authenticated_client(owner)

    created = client.post(
        "/api/v1/accounts/",
        {
            "mobile": " 13800000501 ",
            "password": "new-account-password",
            "role_codes": ["coach"],
        },
        format="json",
    )
    account_id = created.json()["data"]["id"]
    detail = client.get(f"/api/v1/accounts/{account_id}")
    listed = client.get("/api/v1/accounts/")

    assert created.status_code == 201
    assert created.json()["data"] == {
        "id": account_id,
        "mobile": "13800000501",
        "status": "active",
        "roles": ["coach"],
        "coach_profile_id": None,
        "member_profile_id": None,
    }
    assert detail.status_code == 200
    assert detail.json() == created.json()
    assert [item["id"] for item in listed.json()["data"]] == [
        str(owner.id),
        account_id,
    ]
    assert listed.json()["meta"] == {"page_size": 50}
    assert listed.json()["links"] == {"next": None}


def test_owner_changes_status_and_adds_and_removes_role() -> None:
    owner = account_with_roles(mobile="13800000502", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000503", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)

    added = client.post(f"/api/v1/accounts/{target.id}/roles/owner", {}, format="json")
    disabled = client.patch(
        f"/api/v1/accounts/{target.id}",
        {"status": "disabled"},
        format="json",
    )
    removed = client.delete(f"/api/v1/accounts/{target.id}/roles/owner")

    assert added.status_code == 204
    assert disabled.status_code == 204
    assert removed.status_code == 204
    target.refresh_from_db()
    assert target.status == UserAccount.Status.DISABLED
    assert list(target.roles.order_by("code").values_list("code", flat=True)) == [
        "coach"
    ]


@pytest.mark.parametrize("method", ["get", "post", "patch", "delete"])
def test_anonymous_requests_return_uniform_401(method: str) -> None:
    client = APIClient()
    url = "/api/v1/accounts/" if method in {"get", "post"} else "/api/v1/accounts/999"
    response = getattr(client, method)(url, {}, format="json")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
    assert response["WWW-Authenticate"] == "Session"


def test_non_owner_cannot_list_create_or_probe_detail() -> None:
    coach = account_with_roles(mobile="13800000504", roles=(Role.Code.COACH,))
    target = account_with_roles(mobile="13800000505", roles=(Role.Code.MEMBER,))
    client = authenticated_client(coach)

    listed = client.get("/api/v1/accounts/")
    created = client.post(
        "/api/v1/accounts/",
        {
            "mobile": "13800000506",
            "password": "new-account-password",
            "role_codes": ["coach"],
        },
        format="json",
    )
    detail = client.get(f"/api/v1/accounts/{target.id}")
    missing = client.get("/api/v1/accounts/999999")

    assert listed.status_code == 403
    assert created.status_code == 403
    assert detail.status_code == 403
    assert missing.status_code == 403
    assert all(
        response.json()["error"]["code"] == "permission_denied"
        for response in (listed, created, detail, missing)
    )


def test_owner_coach_union_can_manage_accounts() -> None:
    actor = account_with_roles(
        mobile="13800000507",
        roles=(Role.Code.OWNER, Role.Code.COACH),
    )
    client = authenticated_client(actor)

    response = client.get("/api/v1/accounts/")

    assert response.status_code == 200
    assert response.json()["data"][0]["roles"] == ["coach", "owner"]


def test_authenticated_account_write_requires_csrf() -> None:
    owner = account_with_roles(mobile="13800000531", roles=(Role.Code.OWNER,))
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(owner)

    response = client.post(
        "/api/v1/accounts/",
        {
            "mobile": "13800000532",
            "password": "new-account-password",
            "role_codes": ["coach"],
        },
        format="json",
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_authenticated_account_write_accepts_latest_csrf_token() -> None:
    owner = account_with_roles(mobile="13800000533", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000534", roles=(Role.Code.COACH,))
    client = APIClient(enforce_csrf_checks=True)

    csrf_response = client.get("/api/v1/auth/session")
    anonymous_token = csrf_response.cookies["csrftoken"].value
    login_response = client.post(
        "/api/v1/auth/session",
        {"login": owner.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=anonymous_token,
    )
    authenticated_token = client.cookies["csrftoken"].value
    response = client.patch(
        f"/api/v1/accounts/{target.id}",
        {"status": "disabled"},
        format="json",
        HTTP_X_CSRFTOKEN=authenticated_token,
    )

    assert login_response.status_code == 200
    assert authenticated_token != anonymous_token
    assert response.status_code == 204
    target.refresh_from_db()
    assert target.status == UserAccount.Status.DISABLED


def test_owner_missing_account_and_role_return_uniform_404() -> None:
    owner = account_with_roles(mobile="13800000508", roles=(Role.Code.OWNER,))
    client = authenticated_client(owner)

    detail = client.get("/api/v1/accounts/999999")
    role = client.post("/api/v1/accounts/999999/roles/coach", {}, format="json")

    assert detail.status_code == 404
    assert role.status_code == 404
    assert detail.json()["error"]["code"] == "resource_not_found"
    assert role.json()["error"]["code"] == "resource_not_found"


def test_business_conflicts_remain_409() -> None:
    owner = account_with_roles(mobile="13800000509", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000510", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)

    duplicate_mobile = client.post(
        "/api/v1/accounts/",
        {
            "mobile": target.mobile,
            "password": "new-account-password",
            "role_codes": ["coach"],
        },
        format="json",
    )
    duplicate_role = client.post(
        f"/api/v1/accounts/{target.id}/roles/coach",
        {},
        format="json",
    )
    last_owner = client.patch(
        f"/api/v1/accounts/{owner.id}",
        {"status": "disabled"},
        format="json",
    )

    assert duplicate_mobile.status_code == 409
    assert duplicate_mobile.json()["error"]["code"] == "account_mobile_conflict"
    assert duplicate_role.status_code == 409
    assert duplicate_role.json()["error"]["code"] == "role_already_assigned"
    assert last_owner.status_code == 409
    assert last_owner.json()["error"]["code"] == "last_active_owner"


def test_writes_reject_unknown_fields_and_invalid_values() -> None:
    owner = account_with_roles(mobile="13800000511", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000512", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)

    unknown = client.patch(
        f"/api/v1/accounts/{target.id}",
        {"status": "disabled", "unexpected": True},
        format="json",
    )
    invalid = client.patch(
        f"/api/v1/accounts/{target.id}",
        {"status": "unknown"},
        format="json",
    )
    role_body = client.post(
        f"/api/v1/accounts/{target.id}/roles/owner",
        {"unexpected": True},
        format="json",
    )

    assert unknown.status_code == 400
    assert unknown.json()["error"]["code"] == "invalid_request"
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "validation_error"
    assert role_body.status_code == 400
    assert role_body.json()["error"]["code"] == "invalid_request"


@pytest.mark.parametrize(
    "raw_body",
    ['[{"unexpected": true}]', '["unexpected"]', '"unexpected"', "null"],
)
def test_role_writes_reject_non_object_json_without_500(raw_body: str) -> None:
    owner = account_with_roles(mobile="13800000514", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000515", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)

    response = client.post(
        f"/api/v1/accounts/{target.id}/roles/owner",
        raw_body,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


@pytest.mark.parametrize(
    ("method", "url", "raw_body"),
    [
        ("post", "/api/v1/accounts/", '[{"mobile": "13800000535"}]'),
        ("patch", "/api/v1/accounts/{target_id}", '"disabled"'),
    ],
)
def test_serializer_writes_reject_non_object_json_without_500(
    method: str,
    url: str,
    raw_body: str,
) -> None:
    owner = account_with_roles(mobile="13800000536", roles=(Role.Code.OWNER,))
    target = account_with_roles(mobile="13800000537", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)

    response = getattr(client, method)(
        url.format(target_id=target.id),
        raw_body,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_owner_can_disable_self_and_remove_own_owner_role_with_204() -> None:
    actor = account_with_roles(
        mobile="13800000516",
        roles=(Role.Code.OWNER, Role.Code.COACH),
    )
    account_with_roles(mobile="13800000517", roles=(Role.Code.OWNER,))
    client = authenticated_client(actor)

    removed = client.delete(f"/api/v1/accounts/{actor.id}/roles/owner")

    assert removed.status_code == 204
    assert list(actor.roles.order_by("code").values_list("code", flat=True)) == [
        "coach"
    ]

    second_actor = account_with_roles(
        mobile="13800000518",
        roles=(Role.Code.OWNER,),
    )
    second_client = authenticated_client(second_actor)
    disabled = second_client.patch(
        f"/api/v1/accounts/{second_actor.id}",
        {"status": "disabled"},
        format="json",
    )

    assert disabled.status_code == 204
    second_actor.refresh_from_db()
    assert second_actor.status == UserAccount.Status.DISABLED


def test_list_rejects_unknown_filter() -> None:
    owner = account_with_roles(mobile="13800000513", roles=(Role.Code.OWNER,))
    client = authenticated_client(owner)

    response = client.get("/api/v1/accounts/?status=active")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["status"] == [
        {"code": "unknown_field", "message": "未知参数。"}
    ]


def test_list_uses_opaque_cursor_for_two_pages() -> None:
    owner = account_with_roles(mobile="13800000519", roles=(Role.Code.OWNER,))
    for offset in range(4):
        account_with_roles(
            mobile=f"1380000052{offset}",
            roles=(Role.Code.COACH,),
        )
    client = authenticated_client(owner)

    first = client.get("/api/v1/accounts/?page_size=3")
    second = client.get(first.json()["links"]["next"])

    assert first.status_code == 200
    assert first.json()["meta"] == {"page_size": 3}
    assert len(first.json()["data"]) == 3
    assert "cursor=" in first.json()["links"]["next"]
    assert second.status_code == 200
    assert second.json()["meta"] == {"page_size": 3}
    assert len(second.json()["data"]) == 2
    assert second.json()["links"]["next"] is None
    assert {
        item["id"] for item in first.json()["data"]
    }.isdisjoint(item["id"] for item in second.json()["data"])


@pytest.mark.parametrize("padding", ["=", "=="])
def test_list_rejects_padded_non_canonical_cursor(padding: str) -> None:
    owner = account_with_roles(mobile="13800000538", roles=(Role.Code.OWNER,))
    account_with_roles(mobile="13800000539", roles=(Role.Code.COACH,))
    client = authenticated_client(owner)
    first = client.get("/api/v1/accounts/?page_size=1")
    canonical_cursor = first.json()["links"]["next"].split("cursor=", 1)[1]

    response = client.get(
        f"/api/v1/accounts/?page_size=1&cursor={canonical_cursor}{padding}"
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["cursor"][0][
        "code"
    ] == "invalid_cursor"


@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("page_size=0", "page_size"),
        ("page_size=101", "page_size"),
        ("page_size=abc", "page_size"),
        ("cursor=not-opaque", "cursor"),
        ("page_size=5&page_size=6", "page_size"),
    ],
)
def test_list_rejects_invalid_pagination(query: str, field: str) -> None:
    owner = account_with_roles(mobile="13800000530", roles=(Role.Code.OWNER,))
    client = authenticated_client(owner)

    response = client.get(f"/api/v1/accounts/?{query}")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert field in response.json()["error"]["details"]["fields"]

