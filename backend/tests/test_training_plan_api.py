import base64
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import signing
from django.urls import include, path
from rest_framework.test import APIClient

from application.errors import ConflictError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.training.models import TrainingPlan


pytestmark = pytest.mark.django_db

urlpatterns = [
    path("api/v1/auth/", include("interfaces.api.auth.urls")),
    path("api/v1/", include("interfaces.api.training.urls")),
]


def make_account(mobile: str, *roles: str) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="Strong-test-password-42",
    )
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def client_for(account: UserAccount | None = None) -> APIClient:
    client = APIClient()
    if account is not None:
        client.force_login(account)
    return client


def training_fixture():
    owner = make_account("13800002700", "owner")
    coach_account = make_account("13800002701", "coach")
    member_account = make_account("13800002702", "member")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name="会员甲",
    )
    plan = TrainingPlan.objects.create(member=member, content="初始规划")
    return owner, coach_account, member_account, coach, member, plan


@pytest.mark.urls(__name__)
def test_anonymous_is_401_and_success_uses_string_ids_and_envelope() -> None:
    owner, _, _, _, member, plan = training_fixture()

    anonymous = client_for().get("/api/v1/training-plans")
    detail = client_for(owner).get(
        f"/api/v1/members/{member.id}/training-plan"
    )

    assert anonymous.status_code == 401
    assert anonymous.json()["error"]["code"] == "authentication_required"
    assert detail.status_code == 200
    assert detail.json()["data"] == {
        "id": str(plan.id),
        "member_id": str(member.id),
        "content": "初始规划",
        "created_at": detail.json()["data"]["created_at"],
        "updated_at": detail.json()["data"]["updated_at"],
    }
    assert detail.json()["data"]["created_at"].endswith("Z")
    assert detail.json()["data"]["updated_at"].endswith("Z")


@pytest.mark.urls(__name__)
def test_list_scope_is_shared_by_owner_current_coach_and_member() -> None:
    owner, coach_account, member_account, _, member, plan = training_fixture()
    other_member = Member.objects.create(name="其他会员")
    other_plan = TrainingPlan.objects.create(
        member=other_member,
        content="其他规划",
    )

    owner_ids = [
        item["id"]
        for item in client_for(owner).get("/api/v1/training-plans").json()["data"]
    ]
    coach_ids = [
        item["id"]
        for item in client_for(coach_account)
        .get("/api/v1/training-plans")
        .json()["data"]
    ]
    member_ids = [
        item["id"]
        for item in client_for(member_account)
        .get("/api/v1/training-plans")
        .json()["data"]
    ]

    assert owner_ids == [str(plan.id), str(other_plan.id)]
    assert coach_ids == [str(plan.id)]
    assert member_ids == [str(plan.id)]
    assert (
        client_for(coach_account).get(
            f"/api/v1/members/{other_member.id}/training-plan"
        ).status_code
        == 404
    )


@pytest.mark.urls(__name__)
def test_list_uses_canonical_opaque_cursor_without_duplicates(
    monkeypatch,
) -> None:
    owner = make_account("13800002710", "owner")
    for number in range(5):
        member = Member.objects.create(name=f"会员{number}")
        TrainingPlan.objects.create(member=member, content=f"规划{number}")
    client = client_for(owner)

    monkeypatch.setattr(signing.time, "time", lambda: 1_000_000)
    first = client.get("/api/v1/training-plans?page_size=3")
    monkeypatch.setattr(signing.time, "time", lambda: 2_000_000)
    second = client.get(first.json()["links"]["next"])

    assert first.status_code == 200
    assert first.json()["meta"] == {"page_size": 3}
    assert second.status_code == 200
    assert second.json()["links"]["next"] is None
    first_ids = {item["id"] for item in first.json()["data"]}
    second_ids = {item["id"] for item in second.json()["data"]}
    assert len(first_ids) == 3
    assert len(second_ids) == 2
    assert first_ids.isdisjoint(second_ids)

    cursor = parse_qs(urlparse(first.json()["links"]["next"]).query)["cursor"][0]
    noncanonical = client.get(
        f"/api/v1/training-plans?page_size=3&cursor={cursor}="
    )
    assert noncanonical.status_code == 400
    assert (
        noncanonical.json()["error"]["details"]["fields"]["cursor"][0]["code"]
        == "invalid_cursor"
    )

    payload, signature = cursor.rsplit(":", 1)
    different_id_payload = base64.urlsafe_b64encode(b"999999").decode(
        "ascii"
    ).rstrip("=")
    assert different_id_payload != payload
    payload_tampered = client.get(
        "/api/v1/training-plans?page_size=3&cursor="
        f"{different_id_payload}:{signature}"
    )
    signature_tampered = client.get(
        "/api/v1/training-plans?page_size=3&cursor="
        f"{payload}:{signature[:-1]}{'A' if signature[-1] != 'A' else 'B'}"
    )
    for rejected in (payload_tampered, signature_tampered):
        assert rejected.status_code == 400
        assert (
            rejected.json()["error"]["details"]["fields"]["cursor"][0]["code"]
            == "invalid_cursor"
        )


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("page_size=0", "page_size"),
        ("page_size=101", "page_size"),
        ("page_size=abc", "page_size"),
        ("cursor=not-opaque", "cursor"),
        ("page_size=5&page_size=6", "page_size"),
        ("cursor=MQ&cursor=Mg", "cursor"),
        ("status=active", "status"),
    ],
)
def test_list_rejects_invalid_unknown_and_repeated_query_parameters(
    query: str,
    field: str,
) -> None:
    owner = make_account("13800002711", "owner")
    response = client_for(owner).get(f"/api/v1/training-plans?{query}")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert field in response.json()["error"]["details"]["fields"]


@pytest.mark.urls(__name__)
def test_current_coach_put_creates_then_completely_replaces_one_plan(
    monkeypatch,
) -> None:
    from interfaces.api.training import views as training_views

    coach_account = make_account("13800002720", "coach")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    member = Member.objects.create(current_coach=coach, name="会员甲")
    client = client_for(coach_account)
    real_command = training_views.put_training_plan
    calls = []

    def counted_command(**kwargs):
        calls.append(kwargs)
        return real_command(**kwargs)

    monkeypatch.setattr(training_views, "put_training_plan", counted_command)

    created = client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "首次规划"},
        format="json",
    )
    assert calls == [
        {
            "actor_account_id": coach_account.id,
            "member_id": member.id,
            "content": "首次规划",
        }
    ]

    calls.clear()
    replaced = client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "完整替换"},
        format="json",
    )
    assert calls == [
        {
            "actor_account_id": coach_account.id,
            "member_id": member.id,
            "content": "完整替换",
        }
    ]

    assert created.status_code == 200
    assert replaced.status_code == 200
    assert created.json()["data"]["id"] == replaced.json()["data"]["id"]
    assert replaced.json()["data"]["content"] == "完整替换"
    assert TrainingPlan.objects.get(member=member).content == "完整替换"
    assert TrainingPlan.objects.filter(member=member).count() == 1


@pytest.mark.urls(__name__)
def test_put_calls_one_command_and_maps_business_conflict_to_409(
    monkeypatch,
) -> None:
    _, coach_account, _, _, member, _ = training_fixture()
    calls = []

    def conflicting_command(**kwargs):
        calls.append(kwargs)
        raise ConflictError(code="training_plan_already_exists")

    monkeypatch.setattr(
        "interfaces.api.training.views.put_training_plan",
        conflicting_command,
    )
    response = client_for(coach_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "竞争写入"},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "training_plan_already_exists"
    assert calls == [
        {
            "actor_account_id": coach_account.id,
            "member_id": member.id,
            "content": "竞争写入",
        }
    ]


@pytest.mark.urls(__name__)
def test_owner_and_member_are_read_only_but_owner_coach_uses_current_coach_branch() -> None:
    owner, _, member_account, _, member, _ = training_fixture()
    owner_denied = client_for(owner).put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "老板不能代写"},
        format="json",
    )
    member_denied = client_for(member_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "会员不能代写"},
        format="json",
    )

    owner_coach = make_account("13800002723", "owner", "coach")
    combined_profile = Coach.objects.create(
        account=owner_coach,
        name="老板教练",
    )
    combined_member = Member.objects.create(
        current_coach=combined_profile,
        name="组合角色会员",
    )
    allowed = client_for(owner_coach).put(
        f"/api/v1/members/{combined_member.id}/training-plan",
        {"content": "教练分支写入"},
        format="json",
    )

    assert owner_denied.status_code == 403
    assert member_denied.status_code == 403
    assert allowed.status_code == 200


@pytest.mark.urls(__name__)
def test_reassignment_immediately_hides_old_coach_and_allows_new_coach() -> None:
    _, old_account, _, _, member, _ = training_fixture()
    new_account = make_account("13800002730", "coach")
    new_coach = Coach.objects.create(account=new_account, name="新教练")

    member.current_coach = new_coach
    member.save(update_fields=["current_coach", "updated_at"])

    old_get = client_for(old_account).get(
        f"/api/v1/members/{member.id}/training-plan"
    )
    old_put = client_for(old_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "旧教练越权"},
        format="json",
    )
    new_get = client_for(new_account).get(
        f"/api/v1/members/{member.id}/training-plan"
    )
    new_put = client_for(new_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "新教练接手"},
        format="json",
    )

    assert old_get.status_code == 404
    assert old_put.status_code == 404
    assert new_get.status_code == 200
    assert new_put.status_code == 200


@pytest.mark.urls(__name__)
def test_unassignment_and_disabled_coach_hide_plan_but_disabled_member_keeps_read_only() -> None:
    owner, coach_account, member_account, coach, member, _ = training_fixture()

    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    assert (
        client_for(coach_account).get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 404
    )

    member.status = Member.Status.DISABLED
    member.save(update_fields=["status", "updated_at"])
    assert (
        client_for(member_account).get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 200
    )
    assert (
        client_for(member_account).put(
            f"/api/v1/members/{member.id}/training-plan",
            {"content": "停用会员只读"},
            format="json",
        ).status_code
        == 403
    )
    assert (
        client_for(owner).get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 200
    )

    coach.status = Coach.Status.ACTIVE
    coach.save(update_fields=["status", "updated_at"])
    member.status = Member.Status.ACTIVE
    member.current_coach = None
    member.save(update_fields=["status", "current_coach", "updated_at"])
    assert (
        client_for(coach_account).get(
            f"/api/v1/members/{member.id}/training-plan"
        ).status_code
        == 404
    )


@pytest.mark.urls(__name__)
def test_parent_out_of_scope_and_missing_plan_share_404_without_leaking() -> None:
    _, coach_account, _, _, _, _ = training_fixture()
    hidden_member = Member.objects.create(name="不可见会员")
    visible_member = Member.objects.create(name="当前会员")
    coach = Coach.objects.get(account=coach_account)
    visible_member.current_coach = coach
    visible_member.save(update_fields=["current_coach", "updated_at"])

    hidden = client_for(coach_account).get(
        f"/api/v1/members/{hidden_member.id}/training-plan"
    )
    missing = client_for(coach_account).get(
        f"/api/v1/members/{visible_member.id}/training-plan"
    )

    assert hidden.status_code == missing.status_code == 404
    assert hidden.json()["error"]["code"] == "resource_not_found"
    assert missing.json()["error"]["code"] == "resource_not_found"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("payload", [[], "invalid", None, 0, 42, True, False])
def test_put_rejects_non_object_json(payload) -> None:
    _, coach_account, _, _, member, plan = training_fixture()
    response = client_for(coach_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        payload,
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    plan.refresh_from_db()
    assert plan.content == "初始规划"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    "payload",
    [
        {"content": "合法", "unexpected": True},
        {},
        {"content": ""},
        {"content": "   \n\t"},
        {"content": None},
    ],
)
def test_put_strictly_rejects_unknown_missing_empty_or_null_content(payload) -> None:
    _, coach_account, _, _, member, plan = training_fixture()
    response = client_for(coach_account).put(
        f"/api/v1/members/{member.id}/training-plan",
        payload,
        format="json",
    )

    assert response.status_code == 400
    plan.refresh_from_db()
    assert plan.content == "初始规划"


@pytest.mark.urls(__name__)
def test_scope_is_checked_before_unknown_detail_query_parameter() -> None:
    _, coach_account, _, _, _, _ = training_fixture()
    hidden = Member.objects.create(name="隐藏会员")
    response = client_for(coach_account).put(
        f"/api/v1/members/{hidden.id}/training-plan?unexpected=true",
        {"content": "不应解析"},
        format="json",
    )
    assert response.status_code == 404


@pytest.mark.urls(__name__)
def test_visible_detail_rejects_unknown_query_parameter() -> None:
    owner, _, _, _, member, _ = training_fixture()
    response = client_for(owner).get(
        f"/api/v1/members/{member.id}/training-plan?unexpected=true"
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


@pytest.mark.urls(__name__)
def test_put_requires_csrf_and_accepts_latest_login_token() -> None:
    _, coach_account, _, _, member, _ = training_fixture()
    missing_client = APIClient(enforce_csrf_checks=True)
    missing_client.force_login(coach_account)
    missing = missing_client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "缺少 token"},
        format="json",
    )
    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "csrf_failed"

    client = APIClient(enforce_csrf_checks=True)
    csrf_response = client.get("/api/v1/auth/session")
    anonymous_token = csrf_response.cookies["csrftoken"].value
    login = client.post(
        "/api/v1/auth/session",
        {
            "login": coach_account.mobile,
            "password": "Strong-test-password-42",
        },
        format="json",
        HTTP_X_CSRFTOKEN=anonymous_token,
    )
    latest_token = client.cookies["csrftoken"].value
    written = client.put(
        f"/api/v1/members/{member.id}/training-plan",
        {"content": "合法 token"},
        format="json",
        HTTP_X_CSRFTOKEN=latest_token,
    )

    assert login.status_code == 200
    assert latest_token != anonymous_token
    assert written.status_code == 200


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("post", "/api/v1/training-plans"),
        ("post", "/api/v1/members/{member_id}/training-plan"),
        ("patch", "/api/v1/members/{member_id}/training-plan"),
        ("delete", "/api/v1/members/{member_id}/training-plan"),
    ],
)
def test_unsupported_methods_use_unified_405(method: str, url: str) -> None:
    owner, _, _, _, member, _ = training_fixture()
    response = getattr(client_for(owner), method)(
        url.format(member_id=member.id),
        {"content": "ignored"},
        format="json",
    )
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
