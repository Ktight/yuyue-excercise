from dataclasses import dataclass

from application.errors import NotFoundError, PermissionDenied
from apps.accounts.models import UserAccount
from apps.accounts.policies import account_is_active, can_manage_accounts
from apps.accounts.selectors import account_with_identity, role_codes_for_account


@dataclass(frozen=True, slots=True)
class AccountView:
    account_id: int
    mobile: str
    status: str
    roles: tuple[str, ...]
    coach_profile_id: int | None
    member_profile_id: int | None


def _view(account: UserAccount) -> AccountView:
    try:
        coach_id = account.coach_profile.id
    except UserAccount.coach_profile.RelatedObjectDoesNotExist:
        coach_id = None
    try:
        member_id = account.member_profile.id
    except UserAccount.member_profile.RelatedObjectDoesNotExist:
        member_id = None
    return AccountView(account.id, account.mobile, account.status, role_codes_for_account(account=account), coach_id, member_id)


def _require_owner(actor_account_id: int) -> None:
    actor = account_with_identity(account_id=actor_account_id)
    if actor is None or not account_is_active(status=actor.status) or not can_manage_accounts(role_codes=role_codes_for_account(account=actor)):
        raise PermissionDenied()


def account_detail(*, actor_account_id: int, account_id: int) -> AccountView:
    _require_owner(actor_account_id)
    account = account_with_identity(account_id=account_id)
    if account is None:
        raise NotFoundError(details={"resource": "account", "id": account_id})
    return _view(account)


def list_accounts(*, actor_account_id: int) -> tuple[AccountView, ...]:
    _require_owner(actor_account_id)
    return tuple(_view(account_with_identity(account_id=account_id)) for account_id in UserAccount.objects.order_by("id").values_list("id", flat=True))

