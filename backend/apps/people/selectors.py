from collections.abc import Collection

from django.db.models import QuerySet

from .models import Coach, Member


def locked_coaches(*, coach_ids: Collection[int]) -> tuple[Coach, ...]:
    """Lock coaches in canonical ID order; caller owns the transaction."""
    ids = sorted(set(coach_ids))
    return tuple(Coach.objects.select_for_update().filter(id__in=ids).order_by("id"))


def locked_members(*, member_ids: Collection[int]) -> tuple[Member, ...]:
    """Lock members in canonical ID order; caller owns the transaction."""
    ids = sorted(set(member_ids))
    return tuple(Member.objects.select_for_update().filter(id__in=ids).order_by("id"))


def coach_for_account(*, account_id: int) -> Coach | None:
    return Coach.objects.filter(account_id=account_id).first()


def member_for_account(*, account_id: int) -> Member | None:
    return Member.objects.filter(account_id=account_id).first()


def current_members_for_coach(*, coach_id: int) -> QuerySet[Member]:
    return Member.objects.filter(current_coach_id=coach_id).order_by("id")
