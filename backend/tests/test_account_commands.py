import pytest
from django.db import IntegrityError

import application.commands.accounts as account_commands
from application.commands.accounts import (
    add_account_role,
    bind_coach_profile,
    bind_member_profile,
    create_account,
    remove_account_role,
    set_account_status,
    unbind_coach_profile,
    unbind_member_profile,
)
from application.errors import ConflictError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password="Strong-test-password-42", status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def test_owner_creates_account_with_hashed_password_and_roles() -> None:
    owner = make_account("13800001000", "owner")
    account = create_account(actor_account_id=owner.id, mobile=" 13800001001 ", password="Another-strong-password-42", role_codes=["owner", "coach"])
    assert account.mobile == "13800001001"
    assert account.check_password("Another-strong-password-42")
    assert set(account.roles.values_list("code", flat=True)) == {"owner", "coach"}


def test_non_owner_cannot_manage_accounts() -> None:
    coach = make_account("13800001002", "coach")
    with pytest.raises(PermissionDenied):
        create_account(actor_account_id=coach.id, mobile="13800001003", password="Another-strong-password-42", role_codes=["member"])
    assert not UserAccount.objects.filter(mobile="13800001003").exists()


def test_member_role_cannot_be_combined_and_account_keeps_one_role() -> None:
    owner = make_account("13800001004", "owner")
    target = make_account("13800001005", "coach")
    with pytest.raises(ConflictError, match="组合"):
        add_account_role(actor_account_id=owner.id, account_id=target.id, role_code="member")
    with pytest.raises(ConflictError) as raised:
        remove_account_role(actor_account_id=owner.id, account_id=target.id, role_code="coach")
    assert raised.value.code == "account_requires_role"


def test_last_active_owner_cannot_be_disabled_or_lose_owner_role() -> None:
    owner = make_account("13800001006", "owner", "coach")
    with pytest.raises(ConflictError) as disabled:
        set_account_status(actor_account_id=owner.id, account_id=owner.id, status="disabled")
    assert disabled.value.code == "last_active_owner"
    with pytest.raises(ConflictError) as removed:
        remove_account_role(actor_account_id=owner.id, account_id=owner.id, role_code="owner")
    assert removed.value.code == "last_active_owner"


def test_another_active_owner_allows_owner_reduction() -> None:
    actor = make_account("13800001007", "owner")
    target = make_account("13800001008", "owner", "coach")
    remove_account_role(actor_account_id=actor.id, account_id=target.id, role_code="owner")
    set_account_status(actor_account_id=actor.id, account_id=target.id, status="disabled")
    assert set(target.roles.values_list("code", flat=True)) == {"coach"}


def test_profile_binding_requires_role_and_role_removal_requires_unbind() -> None:
    owner = make_account("13800001009", "owner")
    target = make_account("13800001010", "coach")
    coach_profile = Coach.objects.create(name="教练甲")
    member_profile = Member.objects.create(name="会员甲")
    bind_coach_profile(actor_account_id=owner.id, account_id=target.id, profile_id=coach_profile.id)
    with pytest.raises(ConflictError) as still_bound:
        remove_account_role(actor_account_id=owner.id, account_id=target.id, role_code="coach")
    assert still_bound.value.code == "profile_must_be_unbound"
    with pytest.raises(ConflictError) as missing_role:
        bind_member_profile(actor_account_id=owner.id, account_id=target.id, profile_id=member_profile.id)
    assert missing_role.value.code == "profile_role_required"
    unbind_coach_profile(actor_account_id=owner.id, account_id=target.id, profile_id=coach_profile.id)
    add_account_role(actor_account_id=owner.id, account_id=target.id, role_code="owner")
    remove_account_role(actor_account_id=owner.id, account_id=target.id, role_code="coach")


def test_account_status_does_not_propagate_to_profile() -> None:
    actor = make_account("13800001011", "owner")
    target = make_account("13800001012", "coach")
    profile = Coach.objects.create(account=target, name="教练乙")
    set_account_status(actor_account_id=actor.id, account_id=target.id, status="disabled")
    profile.refresh_from_db()
    assert profile.status == Coach.Status.ACTIVE


def test_invalid_create_rolls_back_account() -> None:
    owner = make_account("13800001013", "owner")
    with pytest.raises(ValidationError):
        create_account(actor_account_id=owner.id, mobile="13800001014", password="Another-strong-password-42", role_codes=["member", "coach"])
    assert not UserAccount.objects.filter(mobile="13800001014").exists()


def test_duplicate_mobile_is_the_only_recognized_create_integrity_conflict() -> None:
    owner = make_account("13800001015", "owner")
    make_account("13800001016", "coach")

    with pytest.raises(ConflictError) as duplicate:
        create_account(
            actor_account_id=owner.id,
            mobile="13800001016",
            password="Another-strong-password-42",
            role_codes=["coach"],
        )

    assert duplicate.value.code == "account_mobile_conflict"


def test_unknown_account_role_integrity_error_is_not_mislabeled(
    monkeypatch,
) -> None:
    owner = make_account("13800001017", "owner")

    def unexpected_integrity_error(*_args, **_kwargs):
        raise IntegrityError("unexpected account-role constraint")

    monkeypatch.setattr(AccountRole.objects, "bulk_create", unexpected_integrity_error)

    with pytest.raises(IntegrityError, match="unexpected account-role"):
        create_account(
            actor_account_id=owner.id,
            mobile="13800001018",
            password="Another-strong-password-42",
            role_codes=["coach"],
        )

    assert not UserAccount.objects.filter(mobile="13800001018").exists()


def test_unknown_account_save_integrity_error_is_not_mislabeled(
    monkeypatch,
) -> None:
    owner = make_account("13800001021", "owner")
    original_save = UserAccount.save

    def unexpected_integrity_error(account, *args, **kwargs):
        if account._state.adding and account.mobile == "13800001022":
            raise IntegrityError("unexpected user-account constraint")
        return original_save(account, *args, **kwargs)

    monkeypatch.setattr(UserAccount, "save", unexpected_integrity_error)

    with pytest.raises(IntegrityError, match="unexpected user-account constraint"):
        create_account(
            actor_account_id=owner.id,
            mobile="13800001022",
            password="Another-strong-password-42",
            role_codes=["coach"],
        )

    assert not UserAccount.objects.filter(mobile="13800001022").exists()
    assert not AccountRole.objects.exclude(account=owner).exists()


def test_member_specialized_binding_commands_are_atomic_public_seam() -> None:
    owner = make_account("13800001019", "owner")
    target = make_account("13800001020", "member")
    profile = Member.objects.create(name="会员乙")

    bind_member_profile(
        actor_account_id=owner.id,
        account_id=target.id,
        profile_id=profile.id,
    )
    unbind_member_profile(
        actor_account_id=owner.id,
        account_id=target.id,
        profile_id=profile.id,
    )

    profile.refresh_from_db()
    assert profile.account_id is None
    assert not hasattr(account_commands, "bind_profile")
    assert not hasattr(account_commands, "unbind_profile")
