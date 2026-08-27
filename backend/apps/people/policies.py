from collections.abc import Collection


def can_update_coach_profile(
    *, role_codes: Collection[str], is_own_profile: bool
) -> bool:
    """Authorize owner management or a coach's own-profile branch."""

    return "owner" in role_codes or (
        "coach" in role_codes and is_own_profile
    )


def can_update_member_personal_profile(
    *, role_codes: Collection[str], is_own_profile: bool
) -> bool:
    """Authorize owner management or a member's own-profile branch."""

    return "owner" in role_codes or (
        "member" in role_codes and is_own_profile
    )

