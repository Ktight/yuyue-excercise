import pytest

from application.errors import NotFoundError, PermissionDenied
from application.queries.training import get_training_plan, list_training_plans
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.training.models import TrainingPlan


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create(mobile=mobile, status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def test_training_plan_queries_apply_owner_coach_member_and_role_union_scopes() -> None:
    owner = make_account("13800002650", "owner")
    coach_account = make_account("13800002651", "coach")
    other_coach_account = make_account("13800002652", "coach")
    member_account = make_account("13800002653", "member")
    other_member_account = make_account("13800002654", "member")
    owner_coach_account = make_account("13800002655", "owner", "coach")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    other_coach = Coach.objects.create(account=other_coach_account, name="教练乙")
    Coach.objects.create(account=owner_coach_account, name="老板教练")
    member = Member.objects.create(
        account=member_account, current_coach=coach, name="会员甲"
    )
    other_member = Member.objects.create(
        account=other_member_account, current_coach=other_coach, name="会员乙"
    )
    plans = [
        TrainingPlan.objects.create(member=member, content="甲计划"),
        TrainingPlan.objects.create(member=other_member, content="乙计划"),
    ]

    assert [item.id for item in list_training_plans(actor_account_id=owner.id)] == [
        item.id for item in plans
    ]
    assert [
        item.id for item in list_training_plans(actor_account_id=coach_account.id)
    ] == [plans[0].id]
    assert [
        item.id for item in list_training_plans(actor_account_id=member_account.id)
    ] == [plans[0].id]
    assert [
        item.id
        for item in list_training_plans(actor_account_id=owner_coach_account.id)
    ] == [item.id for item in plans]


def test_reassignment_and_unassignment_immediately_change_coach_visibility() -> None:
    old_account = make_account("13800002660", "coach")
    new_account = make_account("13800002661", "coach")
    old_coach = Coach.objects.create(account=old_account, name="原教练")
    new_coach = Coach.objects.create(account=new_account, name="新教练")
    member = Member.objects.create(current_coach=old_coach, name="会员")
    plan = TrainingPlan.objects.create(member=member, content="计划")

    assert get_training_plan(
        actor_account_id=old_account.id, member_id=member.id
    ).id == plan.id
    member.current_coach = new_coach
    member.save(update_fields=["current_coach", "updated_at"])
    with pytest.raises(NotFoundError):
        get_training_plan(actor_account_id=old_account.id, member_id=member.id)
    assert get_training_plan(
        actor_account_id=new_account.id, member_id=member.id
    ).id == plan.id
    member.current_coach = None
    member.save(update_fields=["current_coach", "updated_at"])
    with pytest.raises(NotFoundError):
        get_training_plan(actor_account_id=new_account.id, member_id=member.id)


def test_disabled_coach_loses_scope_but_disabled_member_and_owner_keep_read_scope() -> None:
    owner = make_account("13800002670", "owner")
    coach_account = make_account("13800002671", "coach")
    member_account = make_account("13800002672", "member")
    coach = Coach.objects.create(account=coach_account, name="教练")
    member = Member.objects.create(
        account=member_account, current_coach=coach, name="会员"
    )
    plan = TrainingPlan.objects.create(member=member, content="保留计划")
    coach.status = Coach.Status.DISABLED
    member.status = Member.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    member.save(update_fields=["status", "updated_at"])

    with pytest.raises(NotFoundError):
        get_training_plan(actor_account_id=coach_account.id, member_id=member.id)
    assert get_training_plan(
        actor_account_id=member_account.id, member_id=member.id
    ).id == plan.id
    assert get_training_plan(actor_account_id=owner.id, member_id=member.id).id == plan.id


def test_missing_or_invisible_plan_is_not_found_and_disabled_actor_is_denied() -> None:
    coach_account = make_account("13800002680", "coach")
    member_account = make_account("13800002681", "member")
    coach = Coach.objects.create(account=coach_account, name="教练")
    member = Member.objects.create(
        account=member_account, current_coach=coach, name="无规划会员"
    )

    with pytest.raises(NotFoundError):
        get_training_plan(actor_account_id=member_account.id, member_id=member.id)
    coach_account.status = UserAccount.Status.DISABLED
    coach_account.save(update_fields=["status", "updated_at"])
    with pytest.raises(PermissionDenied):
        list_training_plans(actor_account_id=coach_account.id)
