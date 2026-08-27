from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AuthenticatedIdentity:
    account_id: int
    login: str
    roles: tuple[str, ...]
    coach_profile_id: int | None
    member_profile_id: int | None

