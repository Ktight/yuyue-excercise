import pytest

from apps.venues.policies import (
    VenueViewScope,
    can_manage_venues,
    venue_view_scope,
)
from apps.venues.rules import is_supported_venue_status


@pytest.mark.parametrize(
    ("role_codes", "expected"),
    [
        ({"owner"}, True),
        ({"owner", "coach"}, True),
        ({"coach"}, False),
        ({"member"}, False),
        (set(), False),
    ],
)
def test_only_owner_role_can_manage_venues(
    role_codes: set[str], expected: bool
) -> None:
    assert can_manage_venues(role_codes=role_codes) is expected


@pytest.mark.parametrize(
    ("role_codes", "expected"),
    [
        ({"owner"}, VenueViewScope.ALL),
        ({"owner", "coach"}, VenueViewScope.ALL),
        ({"coach"}, VenueViewScope.COURSE_LINKED),
        ({"member"}, VenueViewScope.COURSE_LINKED),
        (set(), VenueViewScope.NONE),
        ({"unknown"}, VenueViewScope.NONE),
    ],
)
def test_venue_view_scope_matches_the_role_matrix(
    role_codes: set[str], expected: VenueViewScope
) -> None:
    assert venue_view_scope(role_codes=role_codes) is expected


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("active", True),
        ("disabled", True),
        ("unknown", False),
        ("", False),
    ],
)
def test_supported_venue_status_is_a_pure_rule(
    status: str, expected: bool
) -> None:
    assert is_supported_venue_status(status) is expected
