import pytest

from apps.people.policies import (
    can_update_coach_profile,
    can_update_member_personal_profile,
)
from apps.people.rules import profile_is_active


@pytest.mark.parametrize(
    ("role_codes", "is_own_profile", "expected"),
    [
        ({"owner"}, False, True),
        ({"coach"}, True, True),
        ({"coach"}, False, False),
        ({"member"}, True, False),
        ({"owner", "coach"}, False, True),
    ],
)
def test_coach_profile_update_policy_matrix(
    role_codes: set[str], is_own_profile: bool, expected: bool
) -> None:
    assert (
        can_update_coach_profile(
            role_codes=role_codes,
            is_own_profile=is_own_profile,
        )
        is expected
    )


@pytest.mark.parametrize(
    ("role_codes", "is_own_profile", "expected"),
    [
        ({"owner"}, False, True),
        ({"member"}, True, True),
        ({"member"}, False, False),
        ({"coach"}, True, False),
        ({"owner", "coach"}, False, True),
    ],
)
def test_member_personal_profile_update_policy_matrix(
    role_codes: set[str], is_own_profile: bool, expected: bool
) -> None:
    assert (
        can_update_member_personal_profile(
            role_codes=role_codes,
            is_own_profile=is_own_profile,
        )
        is expected
    )


@pytest.mark.parametrize(
    ("status", "expected"),
    [("active", True), ("disabled", False), ("unknown", False)],
)
def test_profile_active_rule(status: str, expected: bool) -> None:
    assert profile_is_active(status) is expected

