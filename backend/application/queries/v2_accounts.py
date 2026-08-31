"""V2 account read scope."""

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount


def visible_accounts(actor: UserAccount):
    accounts = UserAccount.objects.filter(platform_role__isnull=False)
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return accounts
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return accounts.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return accounts.filter(
            company_id=actor.company_id,
            primary_store_id=actor.primary_store_id,
        )
    raise PermissionDenied()
