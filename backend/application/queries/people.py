from dataclasses import dataclass

from application.errors import NotFoundError, PermissionDenied
from apps.accounts.models import Role, UserAccount
from apps.accounts.policies import account_is_active
from apps.people.models import Coach, Member


@dataclass(frozen=True)
class CoachView:
    id: int
    account_id: int | None
    name: str
    avatar: str
    contact: str
    bio: str
    status: str


@dataclass(frozen=True)
class MemberView:
    id: int
    account_id: int | None
    current_coach_id: int | None
    name: str
    avatar: str
    contact: str
    training_goal: str
    current_condition: str
    precautions: str
    status: str


def _actor(account_id: int) -> tuple[UserAccount, set[str]]:
    try:
        account = UserAccount.objects.get(id=account_id)
    except UserAccount.DoesNotExist:
        raise PermissionDenied() from None
    if not account_is_active(status=account.status):
        raise PermissionDenied()
    return account, set(account.roles.values_list("code", flat=True))


def _coach_view(coach: Coach) -> CoachView:
    return CoachView(coach.id, coach.account_id, coach.name, coach.avatar, coach.contact, coach.bio, coach.status)


def _member_view(member: Member) -> MemberView:
    return MemberView(member.id, member.account_id, member.current_coach_id, member.name, member.avatar, member.contact, member.training_goal, member.current_condition, member.precautions, member.status)


def list_coaches(*, actor_account_id: int) -> tuple[CoachView, ...]:
    account, roles = _actor(actor_account_id)
    queryset = Coach.objects.order_by("id")
    if Role.Code.OWNER not in roles:
        if Role.Code.COACH not in roles:
            return ()
        queryset = queryset.filter(account_id=account.id)
    return tuple(_coach_view(coach) for coach in queryset)


def get_coach(*, actor_account_id: int, coach_id: int) -> CoachView:
    visible = {view.id: view for view in list_coaches(actor_account_id=actor_account_id)}
    try:
        return visible[coach_id]
    except KeyError:
        raise NotFoundError(details={"resource": "coach", "id": coach_id}) from None


def list_members(*, actor_account_id: int) -> tuple[MemberView, ...]:
    account, roles = _actor(actor_account_id)
    queryset = Member.objects.order_by("id")
    if Role.Code.OWNER not in roles:
        if Role.Code.COACH in roles:
            queryset = queryset.filter(
                current_coach__account_id=account.id,
                current_coach__status=Coach.Status.ACTIVE,
                status=Member.Status.ACTIVE,
            )
        elif Role.Code.MEMBER in roles:
            queryset = queryset.filter(
                account_id=account.id,
                status=Member.Status.ACTIVE,
            )
        else:
            return ()
    return tuple(_member_view(member) for member in queryset)


def get_member(*, actor_account_id: int, member_id: int) -> MemberView:
    visible = {view.id: view for view in list_members(actor_account_id=actor_account_id)}
    try:
        return visible[member_id]
    except KeyError:
        raise NotFoundError(details={"resource": "member", "id": member_id}) from None
