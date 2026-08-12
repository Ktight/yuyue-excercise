from collections.abc import Collection

from django.db.models import Prefetch, QuerySet

from .models import AccountRole, Role, UserAccount


def locked_accounts(*, account_ids: Collection[int]) -> tuple[UserAccount, ...]:
    """Lock accounts in canonical ID order; caller owns the transaction."""
    ids = sorted(set(account_ids))
    return tuple(
        UserAccount.objects.select_for_update().filter(id__in=ids).order_by("id")
    )


def locked_role(*, code: str) -> Role | None:
    """Lock one fixed role; caller owns the transaction."""
    return Role.objects.select_for_update().filter(code=code).first()


def locked_roles(*, codes: Collection[str]) -> tuple[Role, ...]:
    """Lock fixed roles in canonical ID order; caller owns the transaction."""
    return tuple(
        Role.objects.select_for_update()
        .filter(code__in=set(codes))
        .order_by("id")
    )


def account_for_login(*, login: str) -> UserAccount | None:
    return UserAccount.objects.filter(mobile=login).first()


def account_with_identity(*, account_id: int) -> UserAccount | None:
    role_links = AccountRole.objects.select_related("role").order_by("role__code")
    return (
        UserAccount.objects.prefetch_related(
            Prefetch("account_roles", queryset=role_links)
        )
        .filter(id=account_id)
        .first()
    )


def role_codes_for_account(*, account: UserAccount) -> tuple[str, ...]:
    prefetched = getattr(account, "_prefetched_objects_cache", {})
    if "account_roles" in prefetched:
        return tuple(link.role.code for link in account.account_roles.all())
    return tuple(
        account.account_roles.order_by("role__code").values_list(
            "role__code", flat=True
        )
    )


def active_accounts() -> QuerySet[UserAccount]:
    return UserAccount.objects.filter(status=UserAccount.Status.ACTIVE).order_by("id")
