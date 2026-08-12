import pytest

from apps.training.policies import (
    can_maintain_training_plan,
    can_view_training_plan,
)
from apps.training.rules import training_plan_content_is_present


@pytest.mark.parametrize(
    ("role_codes", "is_own_member", "is_current_coach", "expected"),
    [
        ({"owner"}, False, False, True),
        ({"member"}, True, False, True),
        ({"member"}, False, False, False),
        ({"coach"}, False, True, True),
        ({"coach"}, False, False, False),
        ({"owner", "coach"}, False, False, True),
        (set(), True, True, False),
    ],
)
def test_training_plan_view_policy(
    role_codes: set[str],
    is_own_member: bool,
    is_current_coach: bool,
    expected: bool,
) -> None:
    assert (
        can_view_training_plan(
            role_codes=role_codes,
            is_own_member=is_own_member,
            is_current_coach=is_current_coach,
        )
        is expected
    )


@pytest.mark.parametrize(
    (
        "role_codes",
        "account_is_active",
        "coach_is_active",
        "member_is_active",
        "is_current_coach",
        "expected",
    ),
    [
        ({"coach"}, True, True, True, True, True),
        ({"coach"}, False, True, True, True, False),
        ({"coach"}, True, False, True, True, False),
        ({"coach"}, True, True, False, True, False),
        ({"coach"}, True, True, True, False, False),
        ({"owner"}, True, True, True, True, False),
        ({"member"}, True, True, True, True, False),
        ({"owner", "coach"}, True, True, True, True, True),
    ],
)
def test_only_an_active_current_coach_can_maintain_a_training_plan(
    role_codes: set[str],
    account_is_active: bool,
    coach_is_active: bool,
    member_is_active: bool,
    is_current_coach: bool,
    expected: bool,
) -> None:
    assert (
        can_maintain_training_plan(
            role_codes=role_codes,
            account_is_active=account_is_active,
            coach_is_active=coach_is_active,
            member_is_active=member_is_active,
            is_current_coach=is_current_coach,
        )
        is expected
    )


@pytest.mark.parametrize(
    ("content", "expected"),
    [("每周三次", True), ("", False), ("   ", False), ("\n\t", False)],
)
def test_training_plan_content_rule(content: str, expected: bool) -> None:
    assert training_plan_content_is_present(content) is expected

