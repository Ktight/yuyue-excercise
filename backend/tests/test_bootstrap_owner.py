import getpass
import io
import secrets

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command
from django.core.management.base import CommandError
from django.http import JsonResponse
from django.test import Client, override_settings
from django.urls import path

from apps.accounts.models import Role, UserAccount


pytestmark = pytest.mark.django_db


def session_probe(request):
    return JsonResponse({"authenticated": request.user.is_authenticated})


urlpatterns = [path("session-probe/", session_probe)]


def generated_password() -> str:
    return f"Test-only-{secrets.token_urlsafe(24)}"


def test_bootstrap_owner_creates_active_password_backed_owner(monkeypatch) -> None:
    password = generated_password()
    answers = iter([password, password])
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: next(answers))
    stdout = io.StringIO()

    call_command(
        "bootstrap_owner",
        mobile="13800000100",
        stdout=stdout,
    )

    account = UserAccount.objects.get(mobile="13800000100")
    assert account.status == UserAccount.Status.ACTIVE
    assert account.password != password
    assert account.check_password(password) is True
    assert list(account.roles.values_list("code", flat=True)) == [Role.Code.OWNER]
    assert password not in stdout.getvalue()


def test_bootstrap_owner_rejects_repeat_when_any_owner_already_exists(
    monkeypatch,
) -> None:
    password = generated_password()
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: password)
    call_command("bootstrap_owner", mobile="13800000101", stdout=io.StringIO())
    existing_owner = UserAccount.objects.get(mobile="13800000101")
    existing_owner.status = UserAccount.Status.DISABLED
    existing_owner.save(update_fields=["status", "updated_at"])

    with pytest.raises(CommandError, match="already initialized"):
        call_command("bootstrap_owner", mobile="13800000102", stdout=io.StringIO())

    assert UserAccount.objects.count() == 1


@override_settings(ROOT_URLCONF=__name__)
def test_bootstrapped_owner_authentication_and_existing_session_follow_status(
    monkeypatch,
) -> None:
    password = generated_password()
    wrong_password = generated_password()
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: password)
    call_command("bootstrap_owner", mobile="13800000103", stdout=io.StringIO())

    authenticated = authenticate(mobile="13800000103", password=password)
    assert authenticated is not None
    assert authenticate(mobile="13800000103", password=wrong_password) is None

    client = Client()
    assert client.login(mobile="13800000103", password=password) is True
    assert client.get("/session-probe/").json() == {"authenticated": True}

    account = UserAccount.objects.get(mobile="13800000103")
    account.status = UserAccount.Status.DISABLED
    account.save(update_fields=["status", "updated_at"])

    assert authenticate(mobile="13800000103", password=password) is None
    assert client.get("/session-probe/").json() == {"authenticated": False}
