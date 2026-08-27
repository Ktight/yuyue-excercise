from collections.abc import Collection


def account_is_active(*, status: str) -> bool:
    return status == "active"


def has_role(*, role_codes: Collection[str], role_code: str) -> bool:
    return role_code in role_codes


def can_manage_accounts(*, role_codes: Collection[str]) -> bool:
    return has_role(role_codes=role_codes, role_code="owner")


def can_change_own_credentials(
    *, account_status: str, is_own_account: bool
) -> bool:
    return account_is_active(status=account_status) and is_own_account

