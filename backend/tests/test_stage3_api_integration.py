import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.training.models import TrainingPlan


pytestmark = pytest.mark.django_db

PASSWORD = "Stage3-integration-password-42"


def make_account(mobile: str, *roles: str) -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password=PASSWORD)
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def logged_in_client(account: UserAccount) -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    anonymous = client.get("/api/v1/auth/session")
    assert anonymous.status_code == 401
    anonymous_token = client.cookies["csrftoken"].value
    login = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=anonymous_token,
    )
    assert login.status_code == 200
    assert client.cookies["csrftoken"].value != anonymous_token
    return client


def csrf(client: APIClient) -> str:
    return client.cookies["csrftoken"].value


def test_training_routes_are_mounted_under_the_versioned_api_root() -> None:
    response = APIClient().get("/api/v1/training-plans")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_real_sessions_csrf_and_role_union_cover_training_plan_put_and_read() -> None:
    owner = make_account("13800002800", "owner")
    coach_account = make_account("13800002801", "coach")
    member_account = make_account("13800002802", "member")
    owner_coach_account = make_account("13800002803", "owner", "coach")
    coach = Coach.objects.create(account=coach_account, name="当前教练")
    owner_coach = Coach.objects.create(
        account=owner_coach_account,
        name="老板教练",
    )
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name="会员",
    )
    combined_member = Member.objects.create(
        current_coach=owner_coach,
        name="组合角色会员",
    )
    coach_client = logged_in_client(coach_account)

    missing_csrf = coach_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "不应写入"},
        format="json",
    )
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["error"]["code"] == "csrf_failed"
    assert not TrainingPlan.objects.filter(member=member).exists()

    created = coach_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "首次规划"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(coach_client),
    )
    replaced = coach_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "完整更新"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(coach_client),
    )
    assert created.status_code == replaced.status_code == 200
    assert created.json()["data"]["id"] == replaced.json()["data"]["id"]
    assert TrainingPlan.objects.get(member=member).content == "完整更新"

    owner_client = logged_in_client(owner)
    member_client = logged_in_client(member_account)
    for read_only_client in (owner_client, member_client):
        assert (
            read_only_client.get(
                f"/api/v1/members/{member.id}/training-plan"
            ).status_code
            == 200
        )
        denied = read_only_client.put(
            f"/api/v1/members/{member.id}/training-plan",
            {"content": "只读角色不得写入"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf(read_only_client),
        )
        assert denied.status_code == 403
        assert denied.json()["error"]["code"] == "permission_denied"

    owner_coach_client = logged_in_client(owner_coach_account)
    allowed = owner_coach_client.put(
        f"/api/v1/members/{combined_member.id}/training-plan",
        {"content": "通过真实当前教练分支"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(owner_coach_client),
    )
    assert allowed.status_code == 200


def test_assignment_unassignment_and_member_disable_take_effect_across_root_apis() -> None:
    owner = make_account("13800002810", "owner")
    old_account = make_account("13800002811", "coach")
    new_account = make_account("13800002812", "coach")
    member_account = make_account("13800002813", "member")
    old_coach = Coach.objects.create(account=old_account, name="原教练")
    new_coach = Coach.objects.create(account=new_account, name="新教练")
    member = Member.objects.create(
        account=member_account,
        current_coach=old_coach,
        name="会员",
    )
    TrainingPlan.objects.create(member=member, content="原规划")
    owner_client = logged_in_client(owner)
    old_client = logged_in_client(old_account)
    new_client = logged_in_client(new_account)
    member_client = logged_in_client(member_account)

    reassigned = owner_client.put(
        f"/api/v1/members/{member.id}/coach-assignment",
        {"coach_id": str(new_coach.id)},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(owner_client),
    )
    assert reassigned.status_code == 200

    assert (
        old_client.get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 404
    )
    old_profile_write = old_client.patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "旧教练不得写入"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(old_client),
    )
    assert old_profile_write.status_code == 404

    assert (
        new_client.get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 200
    )
    new_profile_write = new_client.patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "新教练接手目标"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(new_client),
    )
    new_plan_write = new_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "新教练接手规划"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(new_client),
    )
    assert new_profile_write.status_code == 200
    assert new_plan_write.status_code == 200

    unassigned = owner_client.delete(
        f"/api/v1/members/{member.id}/coach-assignment",
        HTTP_X_CSRFTOKEN=csrf(owner_client),
    )
    assert unassigned.status_code == 204
    assert (
        new_client.get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 404
    )
    assert (
        new_client.patch(
            f"/api/v1/members/{member.id}/training-profile",
            {"training_goal": "解绑后不得写入"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf(new_client),
        ).status_code
        == 404
    )

    disabled = owner_client.patch(
        f"/api/v1/members/{member.id}",
        {"status": "disabled"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(owner_client),
    )
    assert disabled.status_code == 200
    assert (
        member_client.get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 200
    )
    member_write = member_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "停用会员仍只读"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(member_client),
    )
    assert member_write.status_code == 403
    assert (
        owner_client.get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 200
    )


def test_assignment_change_during_put_maps_to_stable_409_without_partial_write(
    monkeypatch,
) -> None:
    coach_account = make_account("13800002820", "coach")
    new_account = make_account("13800002821", "coach")
    coach = Coach.objects.create(account=coach_account, name="原教练")
    new_coach = Coach.objects.create(account=new_account, name="新教练")
    member = Member.objects.create(current_coach=coach, name="竞态会员")
    plan = TrainingPlan.objects.create(member=member, content="原内容")
    import application.commands.training as commands

    original = commands.locked_members

    def changed_assignment(*, member_ids):
        Member.objects.filter(id=member.id).update(current_coach=new_coach)
        return original(member_ids=member_ids)

    monkeypatch.setattr(commands, "locked_members", changed_assignment)
    client = logged_in_client(coach_account)
    response = client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "不得部分写入"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(client),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "member_assignment_changed"
    member.refresh_from_db()
    plan.refresh_from_db()
    assert member.current_coach_id == coach.id
    assert plan.content == "原内容"
