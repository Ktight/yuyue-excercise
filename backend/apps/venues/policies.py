from collections.abc import Collection
from enum import StrEnum


class VenueViewScope(StrEnum):
    ALL = "all"
    COURSE_LINKED = "course_linked"
    NONE = "none"


def can_manage_venues(*, role_codes: Collection[str]) -> bool:
    return "owner" in role_codes


def venue_view_scope(*, role_codes: Collection[str]) -> VenueViewScope:
    if "owner" in role_codes:
        return VenueViewScope.ALL
    if "coach" in role_codes or "member" in role_codes:
        return VenueViewScope.COURSE_LINKED
    return VenueViewScope.NONE
