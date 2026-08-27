from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connection, connections

from application.commands.people import (
    assign_current_coach,
    unassign_current_coach,
)
from application.commands.training import put_training_plan
from application.errors import ApplicationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.training.models import TrainingPlan


pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def fixed_roles() -> None:
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        Role.objects.get_or_create(code=code)


def require_postgres() -> None:
    if connection.vendor != "postgresql":
        pytest.skip("requires real PostgreSQL row locks")


def make_account(mobile: str, *roles: str) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="Stage3-postgres-password-42",
    )
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def run_in_independent_connection(command):
    close_old_connections()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET statement_timeout = '10000ms'")
            cursor.execute("SET lock_timeout = '10000ms'")
        try:
            value = command()
            return ("ok", value)
        except ApplicationError as error:
            return ("error", error.code)
    finally:
        connections.close_all()


def test_same_member_concurrent_first_put_keeps_one_plan_and_stable_loser(
    monkeypatch,
) -> None:
    require_postgres()
    coach_account = make_account("13800002850", "coach")
    coach = Coach.objects.create(account=coach_account, name="并发教练")
    member = Member.objects.create(current_coach=coach, name="并发会员")
    import application.commands.training as commands

    original = commands.locked_accounts
    both_snapshots_loaded = Barrier(2)

    def synchronized_accounts(*, account_ids):
        both_snapshots_loaded.wait(timeout=10)
        return original(account_ids=account_ids)

    monkeypatch.setattr(commands, "locked_accounts", synchronized_accounts)

    def put(content: str):
        plan = put_training_plan(
            actor_account_id=coach_account.id,
            member_id=member.id,
            content=content,
        )
        return plan.content

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                run_in_independent_connection,
                lambda content=content: put(content),
            )
            for content in ("竞争规划甲", "竞争规划乙")
        ]
        results = [future.result(timeout=20) for future in futures]

    assert sorted(result[0] for result in results) == ["error", "ok"]
    assert [result[1] for result in results if result[0] == "error"] == [
        "training_plan_already_exists"
    ]
    assert TrainingPlan.objects.filter(member=member).count() == 1
    assert TrainingPlan.objects.get(member=member).content in {
        "竞争规划甲",
        "竞争规划乙",
    }


@pytest.mark.parametrize("assignment_action", ["reassign", "unassign"])
def test_put_rechecks_assignment_after_competing_change_commits(
    monkeypatch,
    assignment_action: str,
) -> None:
    require_postgres()
    owner = make_account(f"1380000286{0 if assignment_action == 'reassign' else 1}", "owner")
    old_account = make_account(f"1380000287{0 if assignment_action == 'reassign' else 1}", "coach")
    new_account = make_account(f"1380000288{0 if assignment_action == 'reassign' else 1}", "coach")
    member_account = make_account(
        f"1380000289{0 if assignment_action == 'reassign' else 1}",
        "member",
    )
    old_coach = Coach.objects.create(account=old_account, name="原教练")
    new_coach = Coach.objects.create(account=new_account, name="新教练")
    member = Member.objects.create(
        account=member_account,
        current_coach=old_coach,
        name="竞态会员",
    )
    plan = TrainingPlan.objects.create(member=member, content="竞态前内容")
    import application.commands.training as commands

    original = commands.locked_accounts
    put_snapshot_loaded = Barrier(2)
    release_put_to_lock = Barrier(2)

    def paused_accounts(*, account_ids):
        put_snapshot_loaded.wait(timeout=10)
        release_put_to_lock.wait(timeout=10)
        return original(account_ids=account_ids)

    monkeypatch.setattr(commands, "locked_accounts", paused_accounts)

    def old_coach_put():
        return put_training_plan(
            actor_account_id=old_account.id,
            member_id=member.id,
            content="旧教练不得提交",
        )

    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(run_in_independent_connection, old_coach_put)
        put_snapshot_loaded.wait(timeout=10)
        try:
            if assignment_action == "reassign":
                assign_current_coach(
                    actor_account_id=owner.id,
                    member_id=member.id,
                    coach_id=new_coach.id,
                )
            else:
                unassign_current_coach(
                    actor_account_id=owner.id,
                    member_id=member.id,
                )
        finally:
            release_put_to_lock.wait(timeout=10)
        result = future.result(timeout=20)

    assert result == ("error", "member_assignment_changed")
    member.refresh_from_db()
    plan.refresh_from_db()
    expected_coach_id = new_coach.id if assignment_action == "reassign" else None
    assert member.current_coach_id == expected_coach_id
    assert plan.content == "竞态前内容"
    assert TrainingPlan.objects.filter(member=member).count() == 1
