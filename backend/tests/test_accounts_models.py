import pytest
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from apps.accounts.models import AccountRole, Role, UserAccount


pytestmark = pytest.mark.django_db


def test_configured_user_model_and_password_hashing() -> None:
    account = UserAccount.objects.create_user(
        mobile="13800000001",
        password="correct-horse-battery-staple",
    )

    assert get_user_model() is UserAccount
    assert account.password != "correct-horse-battery-staple"
    assert account.check_password("correct-horse-battery-staple") is True
    assert account.is_active is True


def test_default_backend_authenticates_active_account_by_mobile() -> None:
    account = UserAccount.objects.create_user(
        mobile="13800000002",
        password="correct-horse-battery-staple",
    )

    authenticated = authenticate(
        username=account.mobile,
        password="correct-horse-battery-staple",
    )

    assert authenticated == account


def test_default_backend_rejects_disabled_account() -> None:
    UserAccount.objects.create_user(
        mobile="13800000003",
        password="correct-horse-battery-staple",
        status=UserAccount.Status.DISABLED,
    )

    assert (
        authenticate(
            username="13800000003",
            password="correct-horse-battery-staple",
        )
        is None
    )


def test_mobile_is_unique() -> None:
    UserAccount.objects.create_user(mobile="13800000004", password="secret")

    with pytest.raises(IntegrityError), transaction.atomic():
        UserAccount.objects.create_user(mobile="13800000004", password="secret")


def test_user_status_check_constraint_rejects_unknown_value() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        UserAccount.objects.create_user(
            mobile="13800000005",
            password="secret",
            status="unknown",
        )


def test_seed_migration_provides_exact_role_codes() -> None:
    assert set(Role.objects.values_list("code", flat=True)) == {
        Role.Code.OWNER,
        Role.Code.COACH,
        Role.Code.MEMBER,
    }


def test_role_code_is_unique_and_restricted_to_fixed_values() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(code=Role.Code.OWNER)

    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(code="unknown")


def test_account_role_pair_is_unique() -> None:
    account = UserAccount.objects.create_user(
        mobile="13800000006",
        password="secret",
    )
    owner = Role.objects.get(code=Role.Code.OWNER)
    AccountRole.objects.create(account=account, role=owner)

    with pytest.raises(IntegrityError), transaction.atomic():
        AccountRole.objects.create(account=account, role=owner)


def test_account_role_relationship_protects_referenced_rows() -> None:
    account = UserAccount.objects.create_user(
        mobile="13800000007",
        password="secret",
    )
    owner = Role.objects.get(code=Role.Code.OWNER)
    AccountRole.objects.create(account=account, role=owner)

    with pytest.raises(ProtectedError):
        account.delete()

    with pytest.raises(ProtectedError):
        owner.delete()


def test_manager_requires_a_non_blank_mobile() -> None:
    with pytest.raises(ValueError, match="mobile"):
        UserAccount.objects.create_user(mobile="   ", password="secret")
