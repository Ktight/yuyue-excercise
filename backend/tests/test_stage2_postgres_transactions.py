from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connection, connections

from application.commands.accounts import (
    bind_coach_profile,
    remove_account_role,
    set_account_status,
)
from application.commands.people import assign_current_coach, unassign_current_coach
from application.errors import ApplicationError
from apps.accounts.bootstrap import OwnerAlreadyInitialized, create_initial_owner
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member


pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def fixed_roles() -> None:
    """A transactional test flush removes data-migration rows between cases."""
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        Role.objects.get_or_create(code=code)


def require_postgres() -> None:
    if connection.vendor != "postgresql":
        pytest.skip("requires real PostgreSQL row locks")


def make_account(mobile: str, *roles: str) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile, password="Test-password-42"
    )
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def run_competitors(*commands):
    start = Barrier(len(commands))

    def run(command):
        close_old_connections()
        start.wait(timeout=10)
        try:
            command()
            return ("ok", None)
        except (ApplicationError, OwnerAlreadyInitialized) as exc:
            return ("error", getattr(exc, "code", type(exc).__name__))
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=len(commands)) as executor:
        futures = [executor.submit(run, command) for command in commands]
        return [future.result(timeout=20) for future in futures]


def synchronize_account_lock(monkeypatch, module) -> None:
    original = module._locked_accounts
    reached_lock = Barrier(2)

    def synchronized(*account_ids):
        reached_lock.wait(timeout=10)
        return original(*account_ids)

    monkeypatch.setattr(module, "_locked_accounts", synchronized)


def synchronize_role_lock(monkeypatch, module) -> None:
    original = module._locked_role
    reached_lock = Barrier(2)

    def synchronized(code):
        reached_lock.wait(timeout=10)
        return original(code)

    monkeypatch.setattr(module, "_locked_role", synchronized)


def assert_one_success(results, *, loser_codes: set[str]) -> None:
    assert sorted(result[0] for result in results) == ["error", "ok"]
    errors = [result[1] for result in results if result[0] == "error"]
    assert len(errors) == 1
    assert errors[0] in loser_codes


def test_concurrent_owner_reductions_keep_one_active_owner(monkeypatch) -> None:
    require_postgres()
    first = make_account("13800002320", "owner", "coach")
    second = make_account("13800002321", "owner", "coach")
    import application.commands.accounts as commands

    synchronize_role_lock(monkeypatch, commands)

    results = run_competitors(
        lambda: set_account_status(
            actor_account_id=first.id, account_id=first.id, status="disabled"
        ),
        lambda: remove_account_role(
            actor_account_id=second.id, account_id=second.id, role_code="owner"
        ),
    )

    assert_one_success(results, loser_codes={"last_active_owner"})
    assert (
        UserAccount.objects.filter(
            status="active", account_roles__role__code="owner"
        ).count()
        == 1
    )
    first.refresh_from_db()
    second.refresh_from_db()
    active_owner_ids = set(
        UserAccount.objects.filter(
            status="active", account_roles__role__code="owner"
        ).values_list("id", flat=True)
    )
    assert active_owner_ids in ({first.id}, {second.id})


def test_same_account_concurrently_bound_to_two_profiles(monkeypatch) -> None:
    require_postgres()
    owners = [
        make_account("13800002322", "owner"),
        make_account("13800002330", "owner"),
    ]
    target = make_account("13800002323", "coach")
    profiles = [
        Coach.objects.create(name="Coach A"),
        Coach.objects.create(name="Coach B"),
    ]
    import application.commands.accounts as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        *[
            lambda profile=profile, owner=owner: bind_coach_profile(
                actor_account_id=owner.id,
                account_id=target.id,
                profile_id=profile.id,
            )
            for profile, owner in zip(profiles, owners, strict=True)
        ]
    )

    assert_one_success(results, loser_codes={"account_profile_already_bound"})
    assert Coach.objects.filter(account_id=target.id).count() == 1
    assert Coach.objects.filter(account_id=None, id__in=[p.id for p in profiles]).count() == 1


def test_same_profile_concurrently_bound_to_two_accounts(monkeypatch) -> None:
    require_postgres()
    owners = [
        make_account("13800002331", "owner"),
        make_account("13800002332", "owner"),
    ]
    targets = [
        make_account("13800002333", "coach"),
        make_account("13800002334", "coach"),
    ]
    profile = Coach.objects.create(name="Shared profile")
    import application.commands.accounts as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        *[
            lambda owner=owner, target=target: bind_coach_profile(
                actor_account_id=owner.id,
                account_id=target.id,
                profile_id=profile.id,
            )
            for owner, target in zip(owners, targets, strict=True)
        ]
    )

    assert_one_success(results, loser_codes={"profile_already_bound"})
    profile.refresh_from_db()
    assert profile.account_id in {target.id for target in targets}
    assert Coach.objects.filter(id=profile.id).exclude(account_id=None).count() == 1


def test_remove_coach_role_competes_with_profile_binding(monkeypatch) -> None:
    require_postgres()
    owners = [
        make_account("13800002335", "owner"),
        make_account("13800002336", "owner"),
    ]
    target = make_account("13800002337", "owner", "coach")
    profile = Coach.objects.create(name="Contended profile")
    import application.commands.accounts as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        lambda: remove_account_role(
            actor_account_id=owners[0].id,
            account_id=target.id,
            role_code="coach",
        ),
        lambda: bind_coach_profile(
            actor_account_id=owners[1].id,
            account_id=target.id,
            profile_id=profile.id,
        ),
    )

    assert_one_success(
        results, loser_codes={"profile_must_be_unbound", "profile_role_required"}
    )
    target_has_coach = AccountRole.objects.filter(
        account_id=target.id, role__code="coach"
    ).exists()
    profile.refresh_from_db()
    assert (target_has_coach, profile.account_id) in {
        (True, target.id),
        (False, None),
    }


def test_reassignment_competes_with_unassignment(monkeypatch) -> None:
    require_postgres()
    owners = [
        make_account("13800002324", "owner"),
        make_account("13800002338", "owner"),
    ]
    member_account = make_account("13800002325", "member")
    coach_accounts = [
        make_account("13800002326", "coach"),
        make_account("13800002327", "coach"),
    ]
    coaches = [
        Coach.objects.create(account=account, name=f"Coach {index}")
        for index, account in enumerate(coach_accounts)
    ]
    member = Member.objects.create(
        account=member_account, current_coach=coaches[0], name="Member"
    )
    import application.commands.people as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        lambda: assign_current_coach(
            actor_account_id=owners[0].id,
            member_id=member.id,
            coach_id=coaches[1].id,
        ),
        lambda: unassign_current_coach(
            actor_account_id=owners[1].id, member_id=member.id
        ),
    )

    assert_one_success(results, loser_codes={"member_assignment_changed"})
    member.refresh_from_db()
    assert member.current_coach_id in {None, coaches[1].id}


def test_same_member_concurrent_double_assignment(monkeypatch) -> None:
    require_postgres()
    owners = [
        make_account("13800002339", "owner"),
        make_account("13800002340", "owner"),
    ]
    member_account = make_account("13800002341", "member")
    coach_accounts = [
        make_account("13800002342", "coach"),
        make_account("13800002343", "coach"),
    ]
    coaches = [
        Coach.objects.create(account=account, name=str(index))
        for index, account in enumerate(coach_accounts)
    ]
    member = Member.objects.create(
        account=member_account, name="Double assignment member"
    )
    import application.commands.people as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        *[
            lambda owner=owner, coach=coach: assign_current_coach(
                actor_account_id=owner.id,
                member_id=member.id,
                coach_id=coach.id,
            )
            for owner, coach in zip(owners, coaches, strict=True)
        ]
    )

    assert_one_success(results, loser_codes={"member_assignment_changed"})
    member.refresh_from_db()
    assert member.current_coach_id in {coach.id for coach in coaches}


def test_cross_reassignment_uses_sorted_coach_locks_without_deadlock(
    monkeypatch,
) -> None:
    require_postgres()
    owners = [
        make_account("13800002344", "owner"),
        make_account("13800002345", "owner"),
    ]
    coach_accounts = [
        make_account("13800002346", "coach"),
        make_account("13800002347", "coach"),
    ]
    member_accounts = [
        make_account("13800002348", "member"),
        make_account("13800002349", "member"),
    ]
    coaches = [
        Coach.objects.create(account=account, name=str(index))
        for index, account in enumerate(coach_accounts)
    ]
    members = [
        Member.objects.create(account=account, current_coach=coach, name=str(index))
        for index, (account, coach) in enumerate(
            zip(member_accounts, coaches, strict=True)
        )
    ]
    import application.commands.people as commands

    synchronize_account_lock(monkeypatch, commands)
    results = run_competitors(
        lambda: assign_current_coach(
            actor_account_id=owners[0].id,
            member_id=members[0].id,
            coach_id=coaches[1].id,
        ),
        lambda: assign_current_coach(
            actor_account_id=owners[1].id,
            member_id=members[1].id,
            coach_id=coaches[0].id,
        ),
    )

    assert results == [("ok", None), ("ok", None)]
    for member, coach in zip(members, reversed(coaches), strict=True):
        member.refresh_from_db()
        assert member.current_coach_id == coach.id


def test_concurrent_owner_bootstrap_creates_exactly_one_owner() -> None:
    require_postgres()
    mobiles = ["13800002328", "13800002329"]

    results = run_competitors(
        lambda: create_initial_owner(
            mobile=mobiles[0], password="Bootstrap-password-42"
        ),
        lambda: create_initial_owner(
            mobile=mobiles[1], password="Bootstrap-password-42"
        ),
    )

    assert_one_success(results, loser_codes={"OwnerAlreadyInitialized"})
    assert AccountRole.objects.filter(role__code="owner").count() == 1
    assert UserAccount.objects.filter(mobile__in=mobiles).count() == 1
