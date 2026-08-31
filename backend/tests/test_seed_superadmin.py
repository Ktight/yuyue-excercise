import getpass
import io

import pytest
from django.core.management import call_command

from apps.accounts.models import UserAccount


pytestmark = pytest.mark.django_db


def test_seed_superadmin_creates_the_default_active_platform_account(monkeypatch):
    password = "Strong-seed-password-42"
    answers = iter([password, password])
    monkeypatch.setattr(getpass, "getpass", lambda _prompt: next(answers))
    output = io.StringIO()

    call_command("seed_superadmin", stdout=output)

    account = UserAccount.objects.get(mobile="13900000000")
    assert account.name == "超级管理员"
    assert account.platform_role == UserAccount.PlatformRole.SUPER_ADMIN
    assert account.status == UserAccount.Status.ACTIVE
    assert account.company_id is None
    assert account.primary_store_id is None
    assert account.check_password(password) is True
    assert password not in output.getvalue()
