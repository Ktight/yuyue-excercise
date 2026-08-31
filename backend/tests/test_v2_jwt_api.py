import base64
import json

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from datetime import timedelta

from apps.accounts.models import UserAccount
from apps.training.models import MediaReference
from apps.venues.models import Company, Store


pytestmark = pytest.mark.django_db


def _jwt_payload(token: str) -> dict:
    encoded = token.split(".")[1]
    padding = "=" * (-len(encoded) % 4)
    return json.loads(base64.urlsafe_b64decode(encoded + padding))


def test_token_endpoint_issues_access_and_refresh_with_v2_identity_claims():
    account = UserAccount.objects.create_user(
        mobile="13830000001",
        password="Strong-test-password-42",
        name="严格验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )

    response = APIClient().post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    )

    assert response.status_code == 200
    assert set(response.json()) == {"access", "refresh"}
    payload = _jwt_payload(response.json()["access"])
    assert payload["user_id"] == str(account.id)
    assert payload["role"] == UserAccount.PlatformRole.SUPER_ADMIN
    assert payload["name"] == "严格验收超管"


def test_refresh_endpoint_rotates_and_blacklists_the_used_refresh_token():
    account = UserAccount.objects.create_user(
        mobile="13830000002",
        password="Strong-test-password-42",
        name="轮换验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = APIClient()
    issued = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()

    rotated = client.post(
        "/api/token/refresh/",
        {"refresh": issued["refresh"]},
        format="json",
    )
    reused = client.post(
        "/api/token/refresh/",
        {"refresh": issued["refresh"]},
        format="json",
    )

    assert rotated.status_code == 200
    assert set(rotated.json()) == {"access", "refresh"}
    assert rotated.json()["refresh"] != issued["refresh"]
    assert reused.status_code == 401


def test_disabled_account_cannot_refresh_an_existing_token():
    account = UserAccount.objects.create_user(
        mobile="13830000003",
        password="Strong-test-password-42",
        name="停用验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = APIClient()
    issued = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()
    account.status = UserAccount.Status.DISABLED
    account.save(update_fields=["status", "updated_at"])

    refresh_response = client.post(
        "/api/token/refresh/",
        {"refresh": issued["refresh"]},
        format="json",
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {issued['access']}")
    access_response = client.get("/api/auth/profile/")
    client.credentials()
    login_response = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    )

    assert refresh_response.status_code == 401
    assert access_response.status_code == 401
    assert login_response.status_code == 401
    assert "account_disabled" not in json.dumps(refresh_response.json())
    assert "account_disabled" not in json.dumps(access_response.json())


def test_expired_access_token_is_rejected():
    account = UserAccount.objects.create_user(
        mobile="13830000021",
        password="Strong-test-password-42",
        name="过期令牌验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    access = RefreshToken.for_user(account).access_token
    expired_at = timezone.now() - timedelta(minutes=1)
    access.set_exp(from_time=expired_at, lifetime=timedelta(seconds=0))
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    response = client.get("/api/auth/profile/")

    assert response.status_code == 401


def test_login_endpoint_returns_tokens_and_current_user_information():
    account = UserAccount.objects.create_user(
        mobile="13830000004",
        password="Strong-test-password-42",
        name="登录验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )

    response = APIClient().post(
        "/api/auth/login/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    )

    assert response.status_code == 200
    assert set(response.json()) == {"access", "refresh", "user"}
    assert response.json()["user"] == {
        "id": str(account.id),
        "mobile": account.mobile,
        "name": "登录验收超管",
        "avatar": "",
        "role": UserAccount.PlatformRole.SUPER_ADMIN,
        "company_id": None,
        "primary_store_id": None,
        "status": UserAccount.Status.ACTIVE,
    }


def test_login_rejects_an_invalid_password_with_a_stable_error_code():
    account = UserAccount.objects.create_user(
        mobile="13830000018",
        password="Strong-correct-password-42",
        name="错误密码验收账号",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )

    response = APIClient().post(
        "/api/auth/login/",
        {"mobile": account.mobile, "password": "Strong-wrong-password-42"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert response.json()["error"]["details"] == {}
    assert response.json()["error"]["request_id"]


def test_login_reports_a_disabled_account_only_after_the_password_is_verified():
    account = UserAccount.objects.create_user(
        mobile="13830000019",
        password="Strong-correct-password-42",
        name="停用登录验收账号",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
        status=UserAccount.Status.DISABLED,
    )

    response = APIClient().post(
        "/api/auth/login/",
        {"mobile": account.mobile, "password": "Strong-correct-password-42"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "account_disabled"
    assert response.json()["error"]["message"] == "账号已停用，请联系管理员。"


def test_login_does_not_disclose_a_disabled_account_when_the_password_is_wrong():
    account = UserAccount.objects.create_user(
        mobile="13830000020",
        password="Strong-correct-password-42",
        name="停用账号错误密码验收",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
        status=UserAccount.Status.DISABLED,
    )

    response = APIClient().post(
        "/api/auth/login/",
        {"mobile": account.mobile, "password": "Strong-wrong-password-42"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_login_does_not_disclose_whether_an_unknown_mobile_exists():
    response = APIClient().post(
        "/api/auth/login/",
        {"mobile": "13839999999", "password": "Strong-wrong-password-42"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_profile_endpoint_reads_and_updates_the_authenticated_account():
    account = UserAccount.objects.create_user(
        mobile="13830000005",
        password="Strong-test-password-42",
        name="修改前",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    before = client.get("/api/auth/profile/")
    rejected_external_url = client.patch(
        "/api/auth/profile/",
        {"avatar": "https://example.test/avatar.jpg"},
        format="json",
    )
    avatar = MediaReference.objects.create(
        uploaded_by=account,
        purpose=MediaReference.Purpose.AVATAR,
        storage_key=f"media-references/{account.id:032x}",
        thumbnail_storage_key=f"media-thumbnails/{account.id:032x}",
        original_filename="avatar.png",
        content_type="image/png",
        file_size=100,
        thumbnail_file_size=80,
        state=MediaReference.State.AVAILABLE,
    )
    changed = client.patch(
        "/api/auth/profile/",
        {"name": "修改后", "avatar": avatar.reference},
        format="json",
    )

    assert before.status_code == 200
    assert before.json()["name"] == "修改前"
    assert rejected_external_url.status_code == 400
    assert changed.status_code == 200
    assert changed.json()["name"] == "修改后"
    assert changed.json()["avatar"] == avatar.reference
    account.refresh_from_db()
    assert account.name == "修改后"


def test_password_change_revokes_existing_jwt_and_requires_the_new_password():
    account = UserAccount.objects.create_user(
        mobile="13830000006",
        password="Strong-old-password-42",
        name="改密验收超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-old-password-42"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    changed = client.patch(
        "/api/auth/password/",
        {
            "current_password": "Strong-old-password-42",
            "new_password": "Strong-new-password-84",
        },
        format="json",
    )
    stale_access = client.get("/api/auth/profile/")
    client.credentials()
    old_login = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-old-password-42"},
        format="json",
    )
    new_login = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": "Strong-new-password-84"},
        format="json",
    )

    assert changed.status_code == 204
    assert stale_access.status_code == 401
    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_super_admin_creates_and_searches_a_company_admin_account():
    today = timezone.localdate()
    company = Company.objects.create(
        name="严格公司",
        contact_name="负责人",
        contact_mobile="13830000999",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    super_admin = UserAccount.objects.create_user(
        mobile="13830000007",
        password="Strong-test-password-42",
        name="平台超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": super_admin.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    created = client.post(
        "/api/users/",
        {
            "mobile": "13830000008",
            "password": "Strong-test-password-42",
            "name": "新公司管理员",
            "role": UserAccount.PlatformRole.COMPANY_ADMIN,
            "company_id": company.id,
        },
        format="json",
    )
    searched = client.get(
        "/api/users/",
        {"q": "新公司", "role": UserAccount.PlatformRole.COMPANY_ADMIN},
    )

    assert created.status_code == 201
    assert created.json()["role"] == UserAccount.PlatformRole.COMPANY_ADMIN
    assert created.json()["company_id"] == str(company.id)
    assert searched.status_code == 200
    assert searched.json()["results"] == [created.json()]


def test_company_admin_user_management_is_limited_to_its_company():
    today = timezone.localdate()
    first_company = Company.objects.create(
        name="甲公司",
        contact_name="甲",
        contact_mobile="13830000991",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    second_company = Company.objects.create(
        name="乙公司",
        contact_name="乙",
        contact_mobile="13830000992",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
    )
    first_store = Store.objects.create(company=first_company, name="甲一店", address="地址")
    admin = UserAccount.objects.create_user(
        mobile="13830000009",
        password="Strong-test-password-42",
        name="甲管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN,
        company=first_company,
    )
    UserAccount.objects.create_user(
        mobile="13830000010",
        password="Strong-test-password-42",
        name="乙训练师",
        platform_role=UserAccount.PlatformRole.TRAINER,
        company=second_company,
    )
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": admin.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    created = client.post(
        "/api/users/",
        {
            "mobile": "13830000011",
            "password": "Strong-test-password-42",
            "name": "甲学员",
            "role": UserAccount.PlatformRole.STUDENT,
            "company_id": first_company.id,
            "primary_store_id": first_store.id,
            "membership_kind": "count",
            "membership_starts_on": str(today),
            "membership_expires_on": str(today + timedelta(days=30)),
            "membership_balance": 10,
        },
        format="json",
    )
    visible = client.get("/api/users/")
    cross_tenant = client.post(
        "/api/users/",
        {
            "mobile": "13830000012",
            "password": "Strong-test-password-42",
            "name": "越权训练师",
            "role": UserAccount.PlatformRole.TRAINER,
            "company_id": second_company.id,
        },
        format="json",
    )

    assert created.status_code == 201
    assert {item["name"] for item in visible.json()["results"]} == {"甲管理员", "甲学员"}
    assert cross_tenant.status_code == 403


def test_store_manager_creates_a_trainer_only_in_its_store():
    today = timezone.localdate()
    company = Company.objects.create(
        name="店长公司",
        contact_name="负责人",
        contact_mobile="13830000993",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
    )
    own_store = Store.objects.create(company=company, name="本店", address="地址")
    other_store = Store.objects.create(company=company, name="他店", address="地址")
    manager = UserAccount.objects.create_user(
        mobile="13830000013",
        password="Strong-test-password-42",
        name="本店店长",
        platform_role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company,
        primary_store=own_store,
    )
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": manager.mobile, "password": "Strong-test-password-42"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    created = client.post(
        "/api/users/",
        {
            "mobile": "13830000014",
            "password": "Strong-test-password-42",
            "name": "本店训练师",
            "role": UserAccount.PlatformRole.TRAINER,
            "company_id": company.id,
            "primary_store_id": own_store.id,
        },
        format="json",
    )
    wrong_store = client.post(
        "/api/users/",
        {
            "mobile": "13830000015",
            "password": "Strong-test-password-42",
            "name": "他店训练师",
            "role": UserAccount.PlatformRole.TRAINER,
            "company_id": company.id,
            "primary_store_id": other_store.id,
        },
        format="json",
    )

    assert created.status_code == 201
    assert created.json()["primary_store_id"] == str(own_store.id)
    assert wrong_store.status_code == 403


def test_company_admin_account_creation_derives_company_from_authenticated_scope():
    today = timezone.localdate()
    company = Company.objects.create(
        name="自动归属公司", contact_name="负责人", contact_mobile="13830000994",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
    )
    store = Store.objects.create(company=company, name="自动归属门店", address="地址")
    admin = UserAccount.objects.create_user(
        mobile="13830000016", password="Strong-test-password-42", name="公司管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )
    client = APIClient()
    access = client.post(
        "/api/token/", {"mobile": admin.mobile, "password": "Strong-test-password-42"}, format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    created = client.post(
        "/api/users/",
        {
            "mobile": "13830000017", "password": "Strong-test-password-42",
            "name": "自动归属训练师", "role": UserAccount.PlatformRole.TRAINER,
            "primary_store_id": store.id,
        }, format="json",
    )

    assert created.status_code == 201
    assert created.json()["company_id"] == str(company.id)
    assert created.json()["primary_store_id"] == str(store.id)
