from collections.abc import Collection

from .rules import CourseDisplayStatus


_HISTORICAL_STATUSES = frozenset(
    {CourseDisplayStatus.FINISHED, CourseDisplayStatus.CANCELLED}
)


def can_view_course(
    *,
    role_codes: Collection[str],
    is_course_coach: bool,
    is_course_member: bool,
    coach_is_active: bool,
    member_is_active: bool,
    display_status: CourseDisplayStatus,
) -> bool:
    if "owner" in role_codes:
        return True
    if "coach" in role_codes and is_course_coach:
        return coach_is_active or display_status in _HISTORICAL_STATUSES
    if "member" in role_codes and is_course_member:
        return member_is_active or display_status in _HISTORICAL_STATUSES
    return False
