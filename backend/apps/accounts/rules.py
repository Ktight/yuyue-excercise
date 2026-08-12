from collections.abc import Collection


ROLE_CODES = frozenset({"owner", "coach", "member"})


def role_combination_is_valid(*, role_codes: Collection[str]) -> bool:
    codes = set(role_codes)
    if not codes or not codes <= ROLE_CODES:
        return False
    return codes == {"member"} or "member" not in codes


def role_can_bind_profile(*, role_codes: Collection[str], role_code: str) -> bool:
    return role_code in role_codes

