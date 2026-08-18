import pytest
from datetime import timedelta
from django.urls import include, path
from rest_framework.test import APIClient
from django.utils import timezone

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db

urlpatterns = [
    path("api/v1/auth/", include("interfaces.api.auth.urls")),
    path("api/v1/", include("interfaces.api.people.urls")),
]


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="Strong-test-password-42",
        status=status,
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


def people_fixture():
    owner = make_account("13800002000", "owner")
    coach_account = make_account("13800002001", "coach")
    member_account = make_account("13800002002", "member")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name="会员甲",
    )
    return owner, coach_account, member_account, coach, member


@pytest.mark.urls(__name__)
def test_anonymous_is_401_and_owner_lists_string_ids() -> None:
    owner, _, _, coach, _ = people_fixture()
    denied = client_for().get("/api/v1/coaches")
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "authentication_required"

    response = client_for(owner).get("/api/v1/coaches")
    assert response.status_code == 200
    assert response.json() == {
        "data": [
            {
                "id": str(coach.id),
                "account_id": str(coach.account_id),
                "name": "教练甲",
                "avatar": "",
                "contact": "",
                "bio": "",
                "status": "active",
            }
        ],
                "meta": {"page_size": 50},
        "links": {"next": None},
    }


@pytest.mark.urls(__name__)
def test_owner_creates_profiles_and_non_owner_is_403() -> None:
    owner, coach_account, _, _, _ = people_fixture()
    created = client_for(owner).post(
        "/api/v1/coaches",
        {"name": "新教练", "bio": "介绍", "mobile": "13800002997", "password": "12345678"},
        format="json",
    )
    assert created.status_code == 201
    assert created.json()["data"]["name"] == "新教练"

    denied = client_for(coach_account).post(
        "/api/v1/members",
        {"name": "越权会员"},
        format="json",
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "permission_denied"


@pytest.mark.urls(__name__)
def test_owner_creates_coach_with_login_credentials_in_one_request() -> None:
    owner, _, _, _, _ = people_fixture()

    response = client_for(owner).post(
        "/api/v1/coaches",
        {
            "name": "New coach",
            "mobile": "13800002999",
            "password": "12345678",
        },
        format="json",
    )

    assert response.status_code == 201
    coach = Coach.objects.get(id=int(response.json()["data"]["id"]))
    assert coach.account_id is not None
    assert coach.account.mobile == "13800002999"
    assert coach.contact == "13800002999"
    assert coach.account.check_password("12345678")
    assert set(coach.account.roles.values_list("code", flat=True)) == {Role.Code.COACH}


@pytest.mark.urls(__name__)
def test_duplicate_coach_login_mobile_rolls_back_profile_creation() -> None:
    owner, _, _, _, _ = people_fixture()
    make_account("13800002998", "coach")
    before = Coach.objects.count()

    response = client_for(owner).post(
        "/api/v1/coaches",
        {
            "name": "Duplicate coach",
            "mobile": "13800002998",
            "password": "12345678",
        },
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "account_mobile_conflict"
    assert Coach.objects.count() == before


@pytest.mark.urls(__name__)
def test_owner_can_reset_bound_coach_password() -> None:
    owner, coach_account, _, coach, _ = people_fixture()

    response = client_for(owner).patch(
        f"/api/v1/coaches/{coach.id}/credentials",
        {"password": "87654321"},
        format="json",
    )

    assert response.status_code == 204
    coach_account.refresh_from_db()
    assert coach_account.check_password("87654321")
    assert not coach_account.check_password("Strong-test-password-42")


@pytest.mark.urls(__name__)
def test_owner_deletes_only_an_unreferenced_coach_and_its_login_account() -> None:
    owner, _, _, _, _ = people_fixture()
    created = client_for(owner).post(
        "/api/v1/coaches",
        {"name": "Mistake", "mobile": "13800002996", "password": "12345678"},
        format="json",
    )
    coach_id = int(created.json()["data"]["id"])
    account_id = Coach.objects.get(id=coach_id).account_id

    response = client_for(owner).delete(f"/api/v1/coaches/{coach_id}")

    assert response.status_code == 204
    assert not Coach.objects.filter(id=coach_id).exists()
    assert not UserAccount.objects.filter(id=account_id).exists()


@pytest.mark.urls(__name__)
def test_coach_with_business_history_cannot_be_deleted() -> None:
    owner, _, _, coach, member = people_fixture()
    venue = Venue.objects.create(name="History venue", address="Address", status=Venue.Status.ACTIVE)
    Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=timezone.now() + timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=1, hours=1),
    )

    response = client_for(owner).delete(f"/api/v1/coaches/{coach.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "profile_delete_blocked"
    assert Coach.objects.filter(id=coach.id).exists()
    assert UserAccount.objects.filter(id=coach.account_id).exists()


@pytest.mark.urls(__name__)
def test_owner_deletes_only_an_unreferenced_member() -> None:
    owner, _, _, _, _ = people_fixture()
    created = client_for(owner).post(
        "/api/v1/members",
        {"name": "Mistaken member"},
        format="json",
    )
    member_id = int(created.json()["data"]["id"])

    response = client_for(owner).delete(f"/api/v1/members/{member_id}")

    assert response.status_code == 204
    assert not Member.objects.filter(id=member_id).exists()


@pytest.mark.urls(__name__)
def test_member_with_business_history_cannot_be_deleted() -> None:
    owner, _, _, coach, member = people_fixture()
    venue = Venue.objects.create(name="Member history venue", address="Address", status=Venue.Status.ACTIVE)
    Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=timezone.now() + timedelta(days=1),
        ends_at=timezone.now() + timedelta(days=1, hours=1),
    )

    response = client_for(owner).delete(f"/api/v1/members/{member.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "profile_delete_blocked"
    assert Member.objects.filter(id=member.id).exists()
    assert UserAccount.objects.filter(id=member.account_id).exists()


@pytest.mark.urls(__name__)
def test_coach_member_and_owner_coach_scopes_use_role_union() -> None:
    owner, coach_account, member_account, coach, member = people_fixture()
    owner_coach = make_account("13800002003", "owner", "coach")
    Coach.objects.create(account=owner_coach, name="老板教练")

    coach_members = client_for(coach_account).get("/api/v1/members")
    assert [item["id"] for item in coach_members.json()["data"]] == [str(member.id)]
    assert client_for(member_account).get(f"/api/v1/coaches/{coach.id}").status_code == 404
    assert len(client_for(owner_coach).get("/api/v1/members").json()["data"]) == 1


@pytest.mark.urls(__name__)
def test_self_profile_updates_and_out_of_scope_detail_is_404() -> None:
    _, coach_account, member_account, coach, member = people_fixture()
    coach_response = client_for(coach_account).patch(
        f"/api/v1/coaches/{coach.id}",
        {"bio": "本人更新"},
        format="json",
    )
    member_response = client_for(member_account).patch(
        f"/api/v1/members/{member.id}",
        {"contact": "本人更新"},
        format="json",
    )
    assert coach_response.status_code == 200
    assert member_response.status_code == 200

    other = Member.objects.create(name="他人会员")
    hidden = client_for(member_account).get(f"/api/v1/members/{other.id}")
    assert hidden.status_code == 404
    assert hidden.json()["error"]["code"] == "resource_not_found"


@pytest.mark.urls(__name__)
def test_patch_rejects_unknown_and_multi_command_fields_without_writes() -> None:
    owner, _, _, coach, _ = people_fixture()
    unknown = client_for(owner).patch(
        f"/api/v1/coaches/{coach.id}",
        {"nickname": "未知"},
        format="json",
    )
    assert unknown.status_code == 400
    assert unknown.json()["error"]["code"] == "invalid_request"

    mixed = client_for(owner).patch(
        f"/api/v1/coaches/{coach.id}",
        {"name": "不应写入", "account_id": None},
        format="json",
    )
    assert mixed.status_code == 400
    assert mixed.json()["error"]["details"]["fields"]["non_field_errors"][0]["code"] == "multiple_commands_required"
    coach.refresh_from_db()
    assert coach.name == "教练甲"
    assert coach.status == "active"


@pytest.mark.urls(__name__)
def test_list_rejects_unknown_filter_instead_of_ignoring_it() -> None:
    owner, _, _, _, _ = people_fixture()
    response = client_for(owner).get("/api/v1/members?status=active")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["status"][0]["code"] == "unknown_field"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("resource", ["coaches", "members"])
def test_people_lists_use_canonical_cursor_for_two_pages(resource: str) -> None:
    owner, _, _, _, _ = people_fixture()
    for offset in range(4):
        model = Coach if resource == "coaches" else Member
        model.objects.create(name=f"档案{offset}")
    client = client_for(owner)

    first = client.get(f"/api/v1/{resource}?page_size=3")
    second = client.get(first.json()["links"]["next"])

    assert first.status_code == 200
    assert first.json()["meta"] == {"page_size": 3}
    assert len(first.json()["data"]) == 3
    assert second.status_code == 200
    assert len(second.json()["data"]) == 2
    assert second.json()["links"]["next"] is None
    first_ids = {item["id"] for item in first.json()["data"]}
    second_ids = {item["id"] for item in second.json()["data"]}
    assert first_ids.isdisjoint(second_ids)

    cursor = first.json()["links"]["next"].split("cursor=", 1)[1]
    padded = client.get(f"/api/v1/{resource}?page_size=3&cursor={cursor}=")
    assert padded.status_code == 400
    assert padded.json()["error"]["details"]["fields"]["cursor"][0]["code"] == "invalid_cursor"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("resource", ["coaches", "members"])
@pytest.mark.parametrize(
    ("query", "field"),
    [
        ("page_size=0", "page_size"),
        ("page_size=101", "page_size"),
        ("page_size=abc", "page_size"),
        ("cursor=not-opaque", "cursor"),
        ("page_size=5&page_size=6", "page_size"),
        ("status=active", "status"),
    ],
)
def test_people_lists_reject_invalid_pagination(
    resource: str,
    query: str,
    field: str,
) -> None:
    owner, _, _, _, _ = people_fixture()
    response = client_for(owner).get(f"/api/v1/{resource}?{query}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert field in response.json()["error"]["details"]["fields"]


@pytest.mark.urls(__name__)
def test_owner_binding_patch_uses_single_binding_command() -> None:
    owner, coach_account, _, _, _ = people_fixture()
    profile = Coach.objects.create(name="待绑定")
    bound = client_for(owner).patch(
        f"/api/v1/coaches/{profile.id}",
        {"account_id": coach_account.id},
        format="json",
    )
    assert bound.status_code == 409  # account already owns another coach profile
    assert bound.json()["error"]["code"] == "account_profile_already_bound"

    free_account = make_account("13800002004", "coach")
    bound = client_for(owner).patch(
        f"/api/v1/coaches/{profile.id}",
        {"account_id": free_account.id},
        format="json",
    )
    assert bound.status_code == 200
    assert bound.json()["data"]["account_id"] == str(free_account.id)
    unbound = client_for(owner).patch(
        f"/api/v1/coaches/{profile.id}",
        {"account_id": None},
        format="json",
    )
    assert unbound.status_code == 200
    assert unbound.json()["data"]["account_id"] is None


@pytest.mark.urls(__name__)
def test_owner_binds_and_unbinds_member_account() -> None:
    owner, _, _, _, _ = people_fixture()
    account = make_account("13800002006", "member")
    profile = Member.objects.create(name="待绑定会员")
    client = client_for(owner)

    bound = client.patch(
        f"/api/v1/members/{profile.id}",
        {"account_id": account.id},
        format="json",
    )
    unbound = client.patch(
        f"/api/v1/members/{profile.id}",
        {"account_id": None},
        format="json",
    )

    assert bound.status_code == 200
    assert bound.json()["data"]["account_id"] == str(account.id)
    assert unbound.status_code == 200
    assert unbound.json()["data"]["account_id"] is None


@pytest.mark.urls(__name__)
def test_training_profile_permission_and_inactive_conflict() -> None:
    owner, coach_account, _, coach, member = people_fixture()
    updated = client_for(coach_account).patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "增肌"},
        format="json",
    )
    assert updated.status_code == 200
    denied = client_for(owner).patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "老板不能代写"},
        format="json",
    )
    assert denied.status_code == 403

    coach.status = "disabled"
    coach.save(update_fields=["status", "updated_at"])
    hidden = client_for(coach_account).patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "停用后修改"},
        format="json",
    )
    assert hidden.status_code == 404
    assert hidden.json()["error"]["code"] == "resource_not_found"


@pytest.mark.urls(__name__)
def test_owner_coach_uses_coach_branch_but_owner_alone_cannot_write_training() -> None:
    owner_only = make_account("13800002007", "owner")
    owner_coach = make_account("13800002008", "owner", "coach")
    coach = Coach.objects.create(account=owner_coach, name="老板教练")
    member = Member.objects.create(current_coach=coach, name="当前会员")

    allowed = client_for(owner_coach).patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "角色并集教练分支"},
        format="json",
    )
    denied = client_for(owner_only).patch(
        f"/api/v1/members/{member.id}/training-profile",
        {"training_goal": "老板不能替代"},
        format="json",
    )

    assert allowed.status_code == 200
    assert denied.status_code == 403


@pytest.mark.urls(__name__)
def test_disabled_profiles_narrow_scope_but_owner_can_view_and_enable() -> None:
    owner, coach_account, member_account, coach, member = people_fixture()
    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    member.status = Member.Status.DISABLED
    member.save(update_fields=["status", "updated_at"])

    assert client_for(coach_account).get(f"/api/v1/members/{member.id}").status_code == 404
    assert client_for(member_account).get(f"/api/v1/members/{member.id}").status_code == 404
    owner_client = client_for(owner)
    assert owner_client.get(f"/api/v1/coaches/{coach.id}").status_code == 200
    assert owner_client.get(f"/api/v1/members/{member.id}").status_code == 200

    coach_enabled = owner_client.patch(
        f"/api/v1/coaches/{coach.id}", {"status": "active"}, format="json"
    )
    member_enabled = owner_client.patch(
        f"/api/v1/members/{member.id}", {"status": "active"}, format="json"
    )
    assert coach_enabled.status_code == 200
    assert member_enabled.status_code == 200


@pytest.mark.urls(__name__)
def test_owner_puts_and_deletes_coach_assignment() -> None:
    owner, coach_account, _, coach, member = people_fixture()
    other_account = make_account("13800002005", "coach")
    other = Coach.objects.create(account=other_account, name="教练乙")
    member.current_coach = None
    member.save(update_fields=["current_coach", "updated_at"])

    assigned = client_for(owner).put(
        f"/api/v1/members/{member.id}/coach-assignment",
        {"coach_id": other.id},
        format="json",
    )
    assert assigned.status_code == 200
    assert assigned.json()["data"]["current_coach_id"] == str(other.id)

    denied = client_for(other_account).put(
        f"/api/v1/members/{member.id}/coach-assignment",
        {"coach_id": coach.id},
        format="json",
    )
    assert denied.status_code == 403
    removed = client_for(owner).delete(
        f"/api/v1/members/{member.id}/coach-assignment"
    )
    assert removed.status_code == 204
    assert removed.content == b""

    hidden = client_for(coach_account).put(
        f"/api/v1/members/{member.id}/coach-assignment",
        {"coach_id": coach.id},
        format="json",
    )
    assert hidden.status_code == 404


@pytest.mark.urls(__name__)
def test_real_unfinished_course_blocks_assignment_and_profile_disable() -> None:
    owner, _, _, coach, member = people_fixture()
    other_account = make_account("13800002009", "coach")
    other = Coach.objects.create(account=other_account, name="新教练")
    venue = Venue.objects.create(name="课程馆", address="地址", status="active")
    starts_at = timezone.now() + timedelta(hours=1)
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
    )
    client = client_for(owner)

    reassigned = client.put(
        f"/api/v1/members/{member.id}/coach-assignment",
        {"coach_id": other.id},
        format="json",
    )
    disabled = client.patch(
        f"/api/v1/members/{member.id}",
        {"status": "disabled"},
        format="json",
    )

    assert reassigned.status_code == 409
    assert reassigned.json()["error"]["code"] == "unfinished_course_exists"
    assert disabled.status_code == 409
    assert disabled.json()["error"]["code"] == "unfinished_course_exists"
    member.refresh_from_db()
    assert member.current_coach_id == coach.id
    assert member.status == Member.Status.ACTIVE


@pytest.mark.urls(__name__)
def test_status_conflict_maps_to_409() -> None:
    owner, _, _, coach, _ = people_fixture()
    response = client_for(owner).patch(
        f"/api/v1/coaches/{coach.id}",
        {"status": "active"},
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "profile_status_unchanged"


@pytest.mark.urls(__name__)
def test_people_write_csrf_rejects_missing_and_accepts_latest_token() -> None:
    owner, _, _, coach, _ = people_fixture()
    missing_client = APIClient(enforce_csrf_checks=True)
    missing_client.force_login(owner)
    missing = missing_client.patch(
        f"/api/v1/coaches/{coach.id}", {"bio": "缺 token"}, format="json"
    )
    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "csrf_failed"

    client = APIClient(enforce_csrf_checks=True)
    csrf_response = client.get("/api/v1/auth/session")
    anonymous_token = csrf_response.cookies["csrftoken"].value
    login = client.post(
        "/api/v1/auth/session",
        {"login": owner.mobile, "password": "Strong-test-password-42"},
        format="json",
        HTTP_X_CSRFTOKEN=anonymous_token,
    )
    latest_token = client.cookies["csrftoken"].value
    written = client.patch(
        f"/api/v1/coaches/{coach.id}",
        {"bio": "合法 token"},
        format="json",
        HTTP_X_CSRFTOKEN=latest_token,
    )
    assert login.status_code == 200
    assert latest_token != anonymous_token
    assert written.status_code == 200


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    ("method", "url", "raw_body"),
    [
        ("post", "/api/v1/coaches", "[]"),
        ("patch", "/api/v1/coaches/{coach_id}", '"invalid"'),
        ("post", "/api/v1/members", "null"),
        ("patch", "/api/v1/members/{member_id}", "[]"),
        ("patch", "/api/v1/members/{member_id}/training-profile", '"invalid"'),
        ("put", "/api/v1/members/{member_id}/coach-assignment", "[]"),
    ],
)
def test_people_serializer_writes_reject_non_object_json(
    method: str,
    url: str,
    raw_body: str,
) -> None:
    owner, _, _, coach, member = people_fixture()
    response = getattr(client_for(owner), method)(
        url.format(coach_id=coach.id, member_id=member.id),
        raw_body,
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("raw_body", ['{"unexpected": true}', "[]", '"invalid"', "null"])
def test_assignment_delete_rejects_non_empty_or_non_object_body_without_write(
    raw_body: str,
) -> None:
    owner, _, _, coach, member = people_fixture()
    response = client_for(owner).delete(
        f"/api/v1/members/{member.id}/coach-assignment",
        raw_body,
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    member.refresh_from_db()
    assert member.current_coach_id == coach.id


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("get", "/api/v1/coaches/{coach_id}", None),
        ("patch", "/api/v1/coaches/{coach_id}", {"bio": "ignored"}),
        ("get", "/api/v1/members/{member_id}", None),
        ("patch", "/api/v1/members/{member_id}", {"contact": "ignored"}),
        ("patch", "/api/v1/members/{member_id}/training-profile", {"training_goal": "ignored"}),
        ("put", "/api/v1/members/{member_id}/coach-assignment", {"coach_id": 1}),
        ("delete", "/api/v1/members/{member_id}/coach-assignment", None),
    ],
)
def test_detail_and_nested_routes_reject_unknown_query_params(
    method: str,
    url: str,
    body,
) -> None:
    owner, _, _, coach, member = people_fixture()
    response = getattr(client_for(owner), method)(
        url.format(coach_id=coach.id, member_id=member.id) + "?unexpected=true",
        body,
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
