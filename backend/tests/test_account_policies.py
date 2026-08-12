import pytest

from apps.accounts.policies import (
    account_is_active,
    can_change_own_credentials,
    can_manage_accounts,
    has_role,
)


@pytest.mark.parametrize(
    ("status", "expected"),
    [("active", True), ("disabled", False), ("unknown", False)],
)
def test_account_active_policy(status: str, expected: bool) -> None:
    assert account_is_active(status=status) is expected


def test_role_and_account_management_policies_use_union_semantics() -> None:
    assert has_role(role_codes={"owner", "coach"}, role_code="coach") is True
    assert can_manage_accounts(role_codes={"owner", "coach"}) is True
    assert can_manage_accounts(role_codes={"coach"}) is False


@pytest.mark.parametrize(
    ("status", "is_own", "expected"),
    [
        ("active", True, True),
        ("active", False, False),
        ("disabled", True, False),
    ],
)
def test_change_credentials_policy(
    status: str, is_own: bool, expected: bool
) -> None:
    assert (
        can_change_own_credentials(
            account_status=status,
            is_own_account=is_own,
        )
        is expected
    )

