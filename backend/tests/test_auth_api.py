import pytest
from django.conf import settings
from django.urls import include, path
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount


urlpatterns = [
    path("api/v1/auth/", include("interfaces.api.auth.urls")),
]

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.urls(__name__),
]


def create_owner(
    *, mobile: str = "13800000200", password: str = "old-password"
) -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password=password)
    AccountRole.objects.create(
        account=account,
        role=Role.objects.get(code=Role.Code.OWNER),
    )
    return account


def csrf_client() -> tuple[APIClient, str]:
    client = APIClient(enforce_csrf_checks=True)
    response = client.get("/api/v1/auth/session")
    return client, response.cookies["csrftoken"].value


def current_csrf_token(client: APIClient) -> str:
    return client.cookies["csrftoken"].value


def test_session_get_sets_csrf_cookie_and_returns_uniform_401() -> None:
    client = APIClient(enforce_csrf_checks=True)

    response = client.get("/api/v1/auth/session")

    assert response.status_code == 401
    assert response["WWW-Authenticate"] == "Session"
    assert "csrftoken" in response.cookies
    assert response.json()["error"]["code"] == "authentication_required"
    assert response.json()["error"]["details"] == {}
    assert response.json()["error"]["request_id"] == response["X-Request-ID"]


def test_login_requires_csrf_even_for_anonymous_request() -> None:
    account = create_owner()
    client = APIClient(enforce_csrf_checks=True)

    response = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_login_get_identity_and_idempotent_logout() -> None:
    account = create_owner()
    client, csrf_token = csrf_client()
    anonymous_session = client.session
    anonymous_session["pre_login"] = True
    anonymous_session.save()
    old_session_key = client.cookies[settings.SESSION_COOKIE_NAME].value
    old_csrf_token = csrf_token

    login_response = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    new_session_key = client.cookies[settings.SESSION_COOKIE_NAME].value
    new_csrf_token = current_csrf_token(client)
    stale_csrf_response = client.delete(
        "/api/v1/auth/session",
        HTTP_X_CSRFTOKEN=old_csrf_token,
    )
    identity_response = client.get("/api/v1/auth/session")
    logout_response = client.delete(
        "/api/v1/auth/session",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )
    repeated_logout = client.delete(
        "/api/v1/auth/session",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )

    assert login_response.status_code == 200
    assert new_session_key != old_session_key
    assert new_csrf_token != old_csrf_token
    assert stale_csrf_response.status_code == 403
    assert stale_csrf_response.json()["error"]["code"] == "csrf_failed"
    assert login_response.json()["data"] == {
        "account": {"id": str(account.id), "login": account.mobile},
        "roles": ["owner"],
        "coach_profile_id": None,
        "member_profile_id": None,
    }
    assert identity_response.json() == login_response.json()
    assert logout_response.status_code == 204
    assert repeated_logout.status_code == 204


def test_invalid_login_is_generic_and_validation_uses_uniform_envelope() -> None:
    account = create_owner()
    client, csrf_token = csrf_client()

    invalid = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "wrong-password"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    malformed = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "invalid_credentials"
    assert malformed.status_code == 400
    assert malformed.json()["error"]["code"] == "validation_error"
    assert "password" in malformed.json()["error"]["details"]["fields"]


def test_auth_writes_reject_unknown_fields() -> None:
    account = create_owner()
    client, csrf_token = csrf_client()

    login_response = client.post(
        "/api/v1/auth/session",
        {
            "login": account.mobile,
            "password": "old-password",
            "unexpected": True,
        },
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert login_response.status_code == 400
    assert login_response.json()["error"]["code"] == "invalid_request"
    assert login_response.json()["error"]["details"]["fields"]["unexpected"] == [
        {"code": "unknown_field", "message": "未知字段。"}
    ]

    client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )
    credentials_response = client.patch(
        "/api/v1/auth/credentials",
        {
            "current_password": "old-password",
            "new_password": "new-password",
            "unexpected": True,
        },
        format="json",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )

    assert credentials_response.status_code == 400
    assert credentials_response.json()["error"]["code"] == "invalid_request"
    assert credentials_response.json()["error"]["details"]["fields"]["unexpected"] == [
        {"code": "unknown_field", "message": "未知字段。"}
    ]


def test_change_password_keeps_current_session_and_rejects_old_password() -> None:
    account = create_owner()
    client, csrf_token = csrf_client()
    client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    wrong_current = client.patch(
        "/api/v1/auth/credentials",
        {"current_password": "wrong-password", "new_password": "new-password"},
        format="json",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )
    changed = client.patch(
        "/api/v1/auth/credentials",
        {"current_password": "old-password", "new_password": "new-password"},
        format="json",
        HTTP_X_CSRFTOKEN=current_csrf_token(client),
    )
    still_authenticated = client.get("/api/v1/auth/session")

    account.refresh_from_db()
    assert wrong_current.status_code == 401
    assert wrong_current.json()["error"]["code"] == "invalid_credentials"
    assert changed.status_code == 200
    assert still_authenticated.status_code == 200
    assert account.check_password("new-password") is True


def test_disabled_account_old_session_becomes_unauthenticated() -> None:
    account = create_owner()
    client, csrf_token = csrf_client()
    client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    account.status = UserAccount.Status.DISABLED
    account.save(update_fields=["status", "updated_at"])

    response = client.get("/api/v1/auth/session")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_method_and_media_type_errors_use_uniform_envelope() -> None:
    client, csrf_token = csrf_client()

    method_response = client.put(
        "/api/v1/auth/session",
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    media_response = client.post(
        "/api/v1/auth/session",
        "not-json",
        content_type="text/plain",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    assert method_response.status_code == 405
    assert method_response.json()["error"]["code"] == "method_not_allowed"
    assert media_response.status_code == 415
    assert media_response.json()["error"]["code"] == "unsupported_media_type"


def test_unexpected_error_is_generic(monkeypatch) -> None:
    account = create_owner(mobile="13800000201")
    client, csrf_token = csrf_client()
    client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": "old-password"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )

    def fail_identity(*, request):
        raise RuntimeError("sensitive database detail")

    monkeypatch.setattr(
        "interfaces.api.auth.views.current_identity",
        fail_identity,
    )
    response = client.get("/api/v1/auth/session")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "sensitive" not in str(response.json())
