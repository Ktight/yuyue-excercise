import pytest
from django.contrib.auth import SESSION_KEY, authenticate
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpRequest
from django.test import RequestFactory

from application.commands.auth import change_password, login_session, logout_session
from application.errors import AuthenticationRequired, InvalidCredentials
from application.queries.auth import current_identity
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach


pytestmark = pytest.mark.django_db


def session_request() -> HttpRequest:
    request = RequestFactory().post("/")
    SessionMiddleware(lambda _request: None).process_request(request)
    request.session.save()
    return request


def account_with_roles(
    *, mobile: str = "13800000100", password: str = "old-password"
) -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password=password)
    for code in (Role.Code.OWNER, Role.Code.COACH):
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def test_login_rotates_session_and_returns_complete_identity() -> None:
    account = account_with_roles()
    coach = Coach.objects.create(account=account, name="周教练")
    request = session_request()
    anonymous_session_key = request.session.session_key

    identity = login_session(
        request=request,
        login=f"  {account.mobile}  ",
        password="old-password",
    )

    assert request.session.session_key != anonymous_session_key
    assert request.session[SESSION_KEY] == str(account.id)
    assert identity.account_id == account.id
    assert identity.login == account.mobile
    assert identity.roles == ("coach", "owner")
    assert identity.coach_profile_id == coach.id
    assert identity.member_profile_id is None


@pytest.mark.parametrize(
    ("mobile", "password", "disabled"),
    [
        ("13800000101", "wrong-password", False),
        ("13999999999", "old-password", False),
        ("13800000101", "old-password", True),
    ],
)
def test_login_failures_are_generic(
    mobile: str, password: str, disabled: bool
) -> None:
    account = UserAccount.objects.create_user(
        mobile="13800000101",
        password="old-password",
    )
    if disabled:
        account.status = UserAccount.Status.DISABLED
        account.save(update_fields=["status", "updated_at"])

    with pytest.raises(InvalidCredentials) as raised:
        login_session(
            request=session_request(),
            login=mobile,
            password=password,
        )

    assert raised.value.code == "invalid_credentials"
    assert raised.value.message == "登录凭证无效。"
    assert raised.value.details == {}


def test_current_identity_rejects_anonymous_and_disabled_old_session() -> None:
    request = session_request()
    with pytest.raises(AuthenticationRequired):
        current_identity(request=request)

    account = account_with_roles(mobile="13800000102")
    login_session(request=request, login=account.mobile, password="old-password")
    account.status = UserAccount.Status.DISABLED
    account.save(update_fields=["status", "updated_at"])

    with pytest.raises(AuthenticationRequired):
        current_identity(request=request)


def test_logout_is_idempotent() -> None:
    account = account_with_roles(mobile="13800000103")
    request = session_request()
    login_session(request=request, login=account.mobile, password="old-password")

    logout_session(request=request)
    logout_session(request=request)

    assert SESSION_KEY not in request.session
    with pytest.raises(AuthenticationRequired):
        current_identity(request=request)


def test_change_password_requires_old_password_and_preserves_current_session() -> None:
    account = account_with_roles(mobile="13800000104")
    request = session_request()
    login_session(request=request, login=account.mobile, password="old-password")

    with pytest.raises(InvalidCredentials):
        change_password(
            request=request,
            current_password="wrong-password",
            new_password="new-password",
        )

    identity = change_password(
        request=request,
        current_password="old-password",
        new_password="new-password",
    )

    assert identity.account_id == account.id
    assert current_identity(request=request).account_id == account.id
    assert authenticate(username=account.mobile, password="old-password") is None
    assert authenticate(username=account.mobile, password="new-password") == account


def test_password_change_invalidates_another_existing_session() -> None:
    account = account_with_roles(mobile="13800000105")
    current_request = session_request()
    other_request = session_request()
    login_session(
        request=current_request,
        login=account.mobile,
        password="old-password",
    )
    login_session(
        request=other_request,
        login=account.mobile,
        password="old-password",
    )

    change_password(
        request=current_request,
        current_password="old-password",
        new_password="new-password",
    )

    assert current_identity(request=current_request).account_id == account.id
    with pytest.raises(AuthenticationRequired):
        current_identity(request=other_request)
