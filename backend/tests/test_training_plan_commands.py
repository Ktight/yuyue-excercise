import sqlite3

import pytest
from django.db import IntegrityError

from application.commands.training import put_training_plan
from application.errors import ConflictError, PermissionDenied, ValidationError
from application.queries.training import get_training_plan
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.training.models import TrainingPlan


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create(mobile=mobile, status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def assigned_people(*, suffix: str = "0"):
    coach_account = make_account(f"1380000260{suffix}", "coach")
    member_account = make_account(f"1390000260{suffix}", "member")
    coach = Coach.objects.create(account=coach_account, name=f"教练{suffix}")
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name=f"会员{suffix}",
    )
    return coach_account, member_account, coach, member


def test_current_coach_put_creates_then_fully_replaces_training_plan() -> None:
    coach_account, _, _, member = assigned_people()

    created = put_training_plan(
        actor_account_id=coach_account.id,
        member_id=member.id,
        content="第一阶段",
    )
    updated = put_training_plan(
        actor_account_id=coach_account.id,
        member_id=member.id,
        content="第二阶段",
    )

    assert updated.id == created.id
    assert updated.content == "第二阶段"
    assert TrainingPlan.objects.filter(member=member).count() == 1
    assert get_training_plan(
        actor_account_id=coach_account.id, member_id=member.id
    ).content == "第二阶段"


def test_only_current_coach_branch_can_put_plan() -> None:
    coach_account, member_account, _, member = assigned_people()
    other_account = make_account("13800002611", "coach")
    Coach.objects.create(account=other_account, name="其他教练")
    owner = make_account("13800002612", "owner")
    owner_coach = make_account("13800002613", "owner", "coach")
    Coach.objects.create(account=owner_coach, name="老板教练")

    for actor in (other_account, owner, member_account, owner_coach):
        with pytest.raises(PermissionDenied):
            put_training_plan(
                actor_account_id=actor.id,
                member_id=member.id,
                content="越权内容",
            )

    assert not TrainingPlan.objects.filter(member=member).exists()

    member.current_coach = Coach.objects.get(account=owner_coach)
    member.save(update_fields=["current_coach", "updated_at"])
    assert put_training_plan(
        actor_account_id=owner_coach.id,
        member_id=member.id,
        content="以当前教练分支写入",
    ).content == "以当前教练分支写入"


@pytest.mark.parametrize("actor_role", ["owner", "member"])
@pytest.mark.parametrize("member_status", [Member.Status.ACTIVE, Member.Status.DISABLED])
def test_read_only_roles_are_denied_before_unassigned_member_conflicts(
    actor_role: str,
    member_status: str,
) -> None:
    actor = make_account(
        f"1380000263{actor_role[0]}{member_status[0]}",
        actor_role,
    )
    member = Member.objects.create(
        account=actor if actor_role == "member" else None,
        name="已解绑会员",
        status=member_status,
    )
    existing = TrainingPlan.objects.create(member=member, content="保留规划")

    with pytest.raises(PermissionDenied):
        put_training_plan(
            actor_account_id=actor.id,
            member_id=member.id,
            content="只读角色不得写入",
        )

    existing.refresh_from_db()
    assert existing.content == "保留规划"


@pytest.mark.parametrize("disabled_fact", ["account", "coach", "member"])
def test_put_rejects_inactive_facts_without_partial_write(disabled_fact: str) -> None:
    coach_account, _, coach, member = assigned_people(suffix=disabled_fact[0])
    existing = TrainingPlan.objects.create(member=member, content="原内容")
    if disabled_fact == "account":
        coach_account.status = UserAccount.Status.DISABLED
        coach_account.save(update_fields=["status", "updated_at"])
        expected_error = PermissionDenied
    elif disabled_fact == "coach":
        coach.status = Coach.Status.DISABLED
        coach.save(update_fields=["status", "updated_at"])
        expected_error = ConflictError
    else:
        member.status = Member.Status.DISABLED
        member.save(update_fields=["status", "updated_at"])
        expected_error = ConflictError

    with pytest.raises(expected_error):
        put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content="不应保存",
        )

    existing.refresh_from_db()
    assert existing.content == "原内容"


def test_put_rejects_unassigned_member_and_blank_content() -> None:
    coach_account, _, _, member = assigned_people()
    member.current_coach = None
    member.save(update_fields=["current_coach", "updated_at"])

    with pytest.raises(ConflictError) as unassigned:
        put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content="计划",
        )
    assert unassigned.value.code == "member_current_coach_required"

    member.current_coach = Coach.objects.get(account=coach_account)
    member.save(update_fields=["current_coach", "updated_at"])
    for content in ("", " \t\n "):
        with pytest.raises(ValidationError) as blank:
            put_training_plan(
                actor_account_id=coach_account.id,
                member_id=member.id,
                content=content,
            )
        assert blank.value.code == "invalid_training_plan_content"
    assert not TrainingPlan.objects.filter(member=member).exists()


def test_put_revalidates_assignment_after_member_lock(monkeypatch) -> None:
    coach_account, _, _, member = assigned_people()
    new_account = make_account("13800002621", "coach")
    new_coach = Coach.objects.create(account=new_account, name="新教练")
    import application.commands.training as commands

    original = commands.locked_members

    def changed_assignment(*, member_ids):
        Member.objects.filter(id=member.id).update(current_coach=new_coach)
        return original(member_ids=member_ids)

    monkeypatch.setattr(commands, "locked_members", changed_assignment)
    with pytest.raises(ConflictError) as changed:
        put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content="旧教练不应提交",
        )

    assert changed.value.code == "member_assignment_changed"
    assert not TrainingPlan.objects.filter(member=member).exists()


def test_put_converts_member_unique_constraint_and_preserves_existing_plan(
    monkeypatch,
) -> None:
    coach_account, _, _, member = assigned_people()
    existing = TrainingPlan.objects.create(member=member, content="竞争方")
    import application.commands.training as commands

    monkeypatch.setattr(commands, "training_plan_for_member", lambda **kwargs: None)
    with pytest.raises(ConflictError) as conflict:
        put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content="本方",
        )

    assert conflict.value.code == "training_plan_already_exists"
    existing.refresh_from_db()
    assert existing.content == "竞争方"
    assert TrainingPlan.objects.filter(member=member).count() == 1


@pytest.mark.parametrize(
    "native_message",
    [
        "UNIQUE constraint failed: training_trainingplan.member_id, training_trainingplan.content",
        "database disk image is malformed",
    ],
)
def test_put_propagates_unknown_sqlite_integrity_errors_unchanged(
    monkeypatch, native_message: str
) -> None:
    coach_account, _, _, member = assigned_people()
    database_error = IntegrityError(native_message)
    database_error.__cause__ = sqlite3.IntegrityError(native_message)

    def fail_create(**kwargs):
        raise database_error

    monkeypatch.setattr(TrainingPlan.objects, "create", fail_create)

    with pytest.raises(IntegrityError) as raised:
        put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content="不得吞掉未知错误",
        )

    assert raised.value is database_error
    assert not TrainingPlan.objects.filter(member=member).exists()
