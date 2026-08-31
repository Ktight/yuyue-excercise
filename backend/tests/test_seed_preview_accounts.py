import io
import json

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import override_settings

from apps.accounts.management.commands.seed_preview_accounts import PREVIEW_MOBILES, PREVIEW_SLUG
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlementChange, StudentProfile
from apps.venues.models import Company, Store


pytestmark = pytest.mark.django_db


@override_settings(DEBUG=True)
def test_preview_seed_is_local_only_idempotent_and_creates_all_five_scoped_identities():
    first = io.StringIO()
    second = io.StringIO()
    call_command("seed_preview_accounts", stdout=first)
    call_command("seed_preview_accounts", stdout=second)

    first_result = json.loads(first.getvalue())
    second_result = json.loads(second.getvalue())
    assert all(item["password"] for item in first_result["credentials"])
    assert all(item["password"] is None for item in second_result["credentials"])
    company = Company.objects.get(registration_slug=PREVIEW_SLUG)
    store = Store.objects.get(company=company, name="本地预览门店")
    assert company.status == Company.Status.ACTIVE
    assert UserAccount.objects.filter(mobile__in=PREVIEW_MOBILES.values()).count() == 5
    for role, mobile in PREVIEW_MOBILES.items():
        account = UserAccount.objects.get(mobile=mobile)
        assert account.platform_role == role
        assert account.company_id == (None if role == "super_admin" else company.id)
        assert account.primary_store_id == (store.id if role in ["store_manager", "student"] else None)
    student = StudentProfile.objects.get(account__mobile=PREVIEW_MOBILES["student"])
    assert student.primary_trainer.mobile == PREVIEW_MOBILES["trainer"]
    assert MembershipEntitlementChange.objects.filter(
        entitlement=student.membership_entitlement,
        kind=MembershipEntitlementChange.Kind.CREATE,
    ).count() == 1


@override_settings(DEBUG=False)
def test_preview_seed_refuses_non_debug_environment():
    with pytest.raises(CommandError, match="restricted"):
        call_command("seed_preview_accounts", stdout=io.StringIO())


@override_settings(DEBUG=False)
def test_preview_seed_requires_both_explicit_postgresql_e2e_gates(monkeypatch):
    monkeypatch.setattr(connection, "vendor", "postgresql")
    with pytest.raises(CommandError, match="restricted"):
        call_command("seed_preview_accounts", isolated_e2e=True, stdout=io.StringIO())


@override_settings(DEBUG=False)
def test_preview_seed_accepts_only_an_empty_explicit_postgresql_e2e_database(monkeypatch):
    monkeypatch.setattr(connection, "vendor", "postgresql")
    monkeypatch.setenv("NEWYOGA_STRICT_E2E_SEED", "1")
    output = io.StringIO()

    call_command("seed_preview_accounts", isolated_e2e=True, stdout=output)

    result = json.loads(output.getvalue())
    assert result["environment"] == "isolated-postgresql-e2e"
    assert UserAccount.objects.filter(mobile__in=PREVIEW_MOBILES.values()).count() == 5


@override_settings(DEBUG=False)
def test_preview_seed_refuses_postgresql_e2e_database_with_unexpected_identity(monkeypatch):
    monkeypatch.setattr(connection, "vendor", "postgresql")
    monkeypatch.setenv("NEWYOGA_STRICT_E2E_SEED", "1")
    UserAccount.objects.create_user(mobile="13919999999", password="unrelated-local-test")

    with pytest.raises(CommandError, match="non-E2E identities"):
        call_command("seed_preview_accounts", isolated_e2e=True, stdout=io.StringIO())
