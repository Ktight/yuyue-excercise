import pytest

from application.errors import NotFoundError, PermissionDenied
from application.queries.people import get_coach, get_member, list_coaches, list_members
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create(mobile=mobile, status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def test_people_queries_apply_owner_coach_and_member_scopes() -> None:
    owner = make_account("13800001920", "owner")
    coach_account = make_account("13800001921", "coach")
    other_coach_account = make_account("13800001922", "coach")
    member_account = make_account("13800001923", "member")
    other_member_account = make_account("13800001924", "member")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    other_coach = Coach.objects.create(account=other_coach_account, name="教练乙")
    member = Member.objects.create(account=member_account, current_coach=coach, name="会员甲")
    other_member = Member.objects.create(account=other_member_account, current_coach=other_coach, name="会员乙")

    assert [item.id for item in list_coaches(actor_account_id=owner.id)] == [coach.id, other_coach.id]
    assert [item.id for item in list_coaches(actor_account_id=coach_account.id)] == [coach.id]
    assert list_coaches(actor_account_id=member_account.id) == ()
    assert [item.id for item in list_members(actor_account_id=owner.id)] == [member.id, other_member.id]
    assert [item.id for item in list_members(actor_account_id=coach_account.id)] == [member.id]
    assert [item.id for item in list_members(actor_account_id=member_account.id)] == [member.id]


def test_invisible_detail_is_not_found_and_disabled_actor_is_denied() -> None:
    coach_account = make_account("13800001925", "coach")
    other_coach_account = make_account("13800001926", "coach")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    other = Coach.objects.create(account=other_coach_account, name="教练乙")
    member = Member.objects.create(current_coach=other, name="会员甲")
    with pytest.raises(NotFoundError):
        get_coach(actor_account_id=coach_account.id, coach_id=other.id)
    with pytest.raises(NotFoundError):
        get_member(actor_account_id=coach_account.id, member_id=member.id)
    coach_account.status = UserAccount.Status.DISABLED
    coach_account.save(update_fields=["status", "updated_at"])
    with pytest.raises(PermissionDenied):
        get_coach(actor_account_id=coach_account.id, coach_id=coach.id)


def test_disabled_profiles_are_excluded_from_current_self_and_assignment_scope() -> None:
    coach_account = make_account("13800001927", "coach")
    member_account = make_account("13800001928", "member")
    coach = Coach.objects.create(account=coach_account, name="停用教练")
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name="当前会员",
    )

    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    assert list_members(actor_account_id=coach_account.id) == ()
    with pytest.raises(NotFoundError):
        get_member(actor_account_id=coach_account.id, member_id=member.id)

    member.status = Member.Status.DISABLED
    member.save(update_fields=["status", "updated_at"])
    assert list_members(actor_account_id=member_account.id) == ()
    with pytest.raises(NotFoundError):
        get_member(actor_account_id=member_account.id, member_id=member.id)
