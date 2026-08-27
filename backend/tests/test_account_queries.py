import pytest

from application.errors import PermissionDenied
from application.queries.accounts import account_detail, list_accounts
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password="Strong-test-password-42", status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def test_owner_lists_and_reads_accounts_with_roles_profiles_and_status() -> None:
    owner = make_account("13800001100", "owner")
    target = make_account("13800001101", "owner", "coach", status="disabled")
    profile = Coach.objects.create(account=target, name="教练丙")
    detail = account_detail(actor_account_id=owner.id, account_id=target.id)
    assert detail.mobile == target.mobile
    assert detail.status == "disabled"
    assert detail.roles == ("coach", "owner")
    assert detail.coach_profile_id == profile.id
    assert detail.member_profile_id is None
    assert [item.account_id for item in list_accounts(actor_account_id=owner.id)] == [owner.id, target.id]


def test_disabled_or_non_owner_actor_cannot_query_account_management() -> None:
    owner = make_account("13800001102", "owner", status="disabled")
    coach = make_account("13800001103", "coach")
    for actor in (owner, coach):
        with pytest.raises(PermissionDenied):
            list_accounts(actor_account_id=actor.id)

