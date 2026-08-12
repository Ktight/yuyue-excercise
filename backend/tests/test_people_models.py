import pytest
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from apps.accounts.models import UserAccount
from apps.people.models import Coach, Member
from apps.people.selectors import (
    coach_for_account,
    current_members_for_coach,
    member_for_account,
)


pytestmark = pytest.mark.django_db


def test_coach_profile_can_exist_without_an_account() -> None:
    coach = Coach.objects.create(name="林教练")

    coach.refresh_from_db()
    assert coach.account_id is None
    assert coach.name == "林教练"
    assert coach.avatar == ""
    assert coach.contact == ""
    assert coach.bio == ""
    assert coach.status == Coach.Status.ACTIVE


def test_members_can_share_a_current_coach_or_remain_unassigned() -> None:
    coach = Coach.objects.create(name="林教练")
    assigned = Member.objects.create(name="甲会员", current_coach=coach)
    second_assigned = Member.objects.create(name="乙会员", current_coach=coach)
    unassigned = Member.objects.create(name="丙会员")

    assert list(
        coach.current_members.order_by("id").values_list("id", flat=True)
    ) == [assigned.id, second_assigned.id]
    assert unassigned.account_id is None
    assert unassigned.current_coach_id is None
    assert unassigned.avatar == ""
    assert unassigned.contact == ""
    assert unassigned.training_goal == ""
    assert unassigned.current_condition == ""
    assert unassigned.precautions == ""
    assert unassigned.status == Member.Status.ACTIVE


def test_one_account_can_bind_one_profile_of_each_people_type() -> None:
    account = UserAccount.objects.create_user(mobile="13800000200")
    Coach.objects.create(name="教练档案", account=account)
    Member.objects.create(name="会员档案", account=account)

    with pytest.raises(IntegrityError), transaction.atomic():
        Coach.objects.create(name="重复教练档案", account=account)

    with pytest.raises(IntegrityError), transaction.atomic():
        Member.objects.create(name="重复会员档案", account=account)


@pytest.mark.parametrize(
    ("model", "name"),
    [(Coach, "教练"), (Member, "会员")],
)
def test_profile_status_check_constraints_reject_unknown_values(model, name) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(name=name, status="unknown")


def test_people_relationships_protect_referenced_accounts_and_coaches() -> None:
    coach_account = UserAccount.objects.create_user(mobile="13800000201")
    member_account = UserAccount.objects.create_user(mobile="13800000202")
    coach = Coach.objects.create(name="林教练", account=coach_account)
    Member.objects.create(
        name="甲会员",
        account=member_account,
        current_coach=coach,
    )

    with pytest.raises(ProtectedError):
        coach_account.delete()
    with pytest.raises(ProtectedError):
        member_account.delete()
    with pytest.raises(ProtectedError):
        coach.delete()


def test_account_and_profile_statuses_remain_independent() -> None:
    account = UserAccount.objects.create_user(mobile="13800000203")
    coach = Coach.objects.create(name="林教练", account=account)

    account.status = UserAccount.Status.DISABLED
    account.save(update_fields=["status", "updated_at"])
    coach.refresh_from_db()
    assert coach.status == Coach.Status.ACTIVE

    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    account.refresh_from_db()
    assert account.status == UserAccount.Status.DISABLED


def test_people_selectors_query_only_owned_profile_relationships() -> None:
    coach_account = UserAccount.objects.create_user(mobile="13800000204")
    member_account = UserAccount.objects.create_user(mobile="13800000205")
    coach = Coach.objects.create(name="林教练", account=coach_account)
    assigned = Member.objects.create(
        name="甲会员",
        account=member_account,
        current_coach=coach,
        status=Member.Status.DISABLED,
    )
    Member.objects.create(name="未分配会员")

    assert coach_for_account(account_id=coach_account.id) == coach
    assert member_for_account(account_id=member_account.id) == assigned
    assert list(current_members_for_coach(coach_id=coach.id)) == [assigned]
