from collections.abc import Collection
from datetime import datetime

from django.utils import timezone


def can_view_training_plan(
    *,
    role_codes: set[str],
    is_own_member: bool,
    is_current_coach: bool,
) -> bool:
    return (
        "owner" in role_codes
        or ("member" in role_codes and is_own_member)
        or ("coach" in role_codes and is_current_coach)
    )


def can_maintain_training_plan(
    *,
    role_codes: set[str],
    account_is_active: bool,
    coach_is_active: bool,
    member_is_active: bool,
    is_current_coach: bool,
) -> bool:
    return (
        "coach" in role_codes
        and account_is_active
        and coach_is_active
        and member_is_active
        and is_current_coach
    )


def can_view_training_record(
    *,
    role_codes: Collection[str],
    account_is_active: bool,
    is_course_coach: bool,
    is_course_member: bool,
    coach_is_active: bool,
    member_is_active: bool,
    course_is_historical: bool,
) -> bool:
    if not account_is_active:
        return False
    if "owner" in role_codes:
        return True
    if "coach" in role_codes and is_course_coach:
        return coach_is_active or course_is_historical
    if "member" in role_codes and is_course_member:
        return member_is_active or course_is_historical
    return False


def can_maintain_training_record(
    *,
    role_codes: Collection[str],
    account_is_active: bool,
    has_bound_coach: bool,
    coach_is_active: bool,
    is_course_coach: bool,
    course_is_cancelled: bool,
) -> bool:
    return (
        "coach" in role_codes
        and account_is_active
        and has_bound_coach
        and coach_is_active
        and is_course_coach
        and not course_is_cancelled
    )


def can_create_training_record(
    *,
    role_codes: Collection[str],
    account_is_active: bool,
    has_bound_coach: bool,
    coach_is_active: bool,
    is_course_coach: bool,
    course_is_cancelled: bool,
    starts_at: datetime,
    now: datetime,
) -> bool:
    return (
        timezone.is_aware(starts_at)
        and timezone.is_aware(now)
        and now >= starts_at
        and can_maintain_training_record(
            role_codes=role_codes,
            account_is_active=account_is_active,
            has_bound_coach=has_bound_coach,
            coach_is_active=coach_is_active,
            is_course_coach=is_course_coach,
            course_is_cancelled=course_is_cancelled,
        )
    )
