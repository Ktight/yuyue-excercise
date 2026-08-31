from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserAccount
from apps.venues.models import Company, Room, Store


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    access = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": PASSWORD},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


def _company(name: str) -> Company:
    today = timezone.localdate()
    return Company.objects.create(
        name=name,
        contact_name="联系人",
        contact_mobile="13800000000",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )


def test_super_admin_creates_companies_while_company_admin_only_sees_its_tenant():
    own_company = _company("已有租户")
    hidden_company = _company("其他租户")
    super_admin = UserAccount.objects.create_user(
        mobile="13831000001",
        password=PASSWORD,
        name="平台超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    company_admin = UserAccount.objects.create_user(
        mobile="13831000002",
        password=PASSWORD,
        name="公司管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN,
        company=own_company,
    )
    today = timezone.localdate()

    created = _client(super_admin).post(
        "/api/companies/",
        {
            "name": "新租户",
            "contact_name": "新联系人",
            "contact_mobile": "13900000000",
            "contract_starts_on": str(today),
            "contract_ends_on": str(today + timedelta(days=730)),
        },
        format="json",
    )
    visible = _client(company_admin).get("/api/companies/")
    forbidden_create = _client(company_admin).post(
        "/api/companies/",
        {
            "name": "越权租户",
            "contact_name": "联系人",
            "contact_mobile": "13700000000",
            "contract_starts_on": str(today),
            "contract_ends_on": str(today + timedelta(days=365)),
        },
        format="json",
    )
    hidden = _client(company_admin).get(f"/api/companies/{hidden_company.id}/")

    assert created.status_code == 201
    assert created.json()["name"] == "新租户"
    assert created.json()["status"] == "disabled"
    assert created.json()["registration_slug"]
    assert visible.status_code == 200
    assert [item["id"] for item in visible.json()["results"]] == [str(own_company.id)]
    assert forbidden_create.status_code == 403
    assert hidden.status_code == 404


def test_v2_collections_use_the_fixed_twenty_item_page_contract():
    for index in range(21):
        _company(f"分页租户{index:02d}")
    super_admin = UserAccount.objects.create_user(
        mobile="13831000009",
        password=PASSWORD,
        name="分页平台超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    client = _client(super_admin)

    first = client.get("/api/companies/")
    second = client.get("/api/companies/?page=2")

    assert first.status_code == 200
    assert first.json()["count"] == 21
    assert len(first.json()["results"]) == 20
    assert "page=2" in first.json()["next"]
    assert first.json()["previous"] is None
    assert second.status_code == 200
    assert len(second.json()["results"]) == 1
    assert second.json()["next"] is None
    assert second.json()["previous"] is not None


def test_company_admin_creates_store_and_room_from_parent_scope_without_client_company_override():
    own_company = _company("组织甲")
    other_company = _company("组织乙")
    company_admin = UserAccount.objects.create_user(
        mobile="13831000003", password=PASSWORD, name="甲管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=own_company,
    )
    other_admin = UserAccount.objects.create_user(
        mobile="13831000004", password=PASSWORD, name="乙管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=other_company,
    )
    client = _client(company_admin)

    store = client.post(
        "/api/stores/",
        {
            "name": "中心店",
            "address": "瑜伽路 1 号",
            "contact_mobile": "13900000001",
            "business_hours": "07:00-22:00",
            "weekly_business_hours": {
                day: [{"start": "07:00", "end": "22:00"}]
                for day in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
            },
            "status": "active",
        },
        format="json",
    )
    room = client.post(
        "/api/rooms/",
        {
            "store_id": store.json().get("id"),
            "name": "阳光教室",
            "capacity": 12,
            "facilities": ["瑜伽垫", "瑜伽砖"],
            "status": "active",
        },
        format="json",
    )
    detail = client.get(f"/api/stores/{store.json().get('id')}/")
    cross_tenant = _client(other_admin).get(f"/api/stores/{store.json().get('id')}/")

    assert store.status_code == 201
    assert store.json()["company_id"] == str(own_company.id)
    assert room.status_code == 201
    assert room.json()["store_id"] == store.json()["id"]
    assert detail.status_code == 200
    assert detail.json()["rooms"] == [room.json()]
    assert cross_tenant.status_code == 404


def test_store_manager_can_manage_rooms_only_inside_the_assigned_store():
    company = _company("门店范围公司")
    own_store = Store.objects.create(company=company, name="本店", address="本店地址")
    other_store = Store.objects.create(company=company, name="他店", address="他店地址")
    manager = UserAccount.objects.create_user(
        mobile="13831000005", password=PASSWORD, name="门店经理",
        platform_role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company, primary_store=own_store,
    )
    client = _client(manager)

    own = client.post(
        "/api/rooms/",
        {"store_id": own_store.id, "name": "本店教室", "capacity": 8, "facilities": []},
        format="json",
    )
    forbidden = client.post(
        "/api/rooms/",
        {"store_id": other_store.id, "name": "越权教室", "capacity": 8, "facilities": []},
        format="json",
    )
    stores = client.get("/api/stores/")

    assert own.status_code == 201
    assert forbidden.status_code == 403
    assert [item["id"] for item in stores.json()["results"]] == [str(own_store.id)]


def test_store_list_query_count_does_not_grow_with_store_count():
    company = _company("门店查询预算公司")
    admin = UserAccount.objects.create_user(
        mobile="13831000015",
        password=PASSWORD,
        name="查询预算管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN,
        company=company,
    )
    first = Store.objects.create(company=company, name="基准门店", address="地址")
    Room.objects.create(store=first, name="基准教室", capacity=8)
    client = _client(admin)

    with CaptureQueriesContext(connection) as baseline:
        response = client.get("/api/stores/")
    assert response.status_code == 200

    for index in range(5):
        store = Store.objects.create(company=company, name=f"扩展门店{index}", address="地址")
        Room.objects.create(store=store, name=f"扩展教室{index}", capacity=8)

    with CaptureQueriesContext(connection) as expanded:
        response = client.get("/api/stores/")
    assert response.status_code == 200
    assert len(response.json()["results"]) == 6
    assert len(expanded) <= len(baseline) + 1, (len(baseline), len(expanded))


def test_organization_update_and_delete_permissions_preserve_parent_history():
    company = _company("生命周期公司")
    super_admin = UserAccount.objects.create_user(
        mobile="13831000006", password=PASSWORD, name="平台超管",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    admin = UserAccount.objects.create_user(
        mobile="13831000007", password=PASSWORD, name="公司管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )
    store = Store.objects.create(company=company, name="生命周期门店", address="旧地址")
    manager = UserAccount.objects.create_user(
        mobile="13831000008", password=PASSWORD, name="门店经理",
        platform_role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company, primary_store=store,
    )
    room = _client(admin).post(
        "/api/rooms/", {"store_id": store.id, "name": "可编辑教室", "capacity": 8, "facilities": []},
        format="json",
    ).json()

    company_changed = _client(super_admin).patch(
        f"/api/companies/{company.id}/", {"contact_name": "新联系人"}, format="json",
    )
    company_forbidden = _client(admin).patch(
        f"/api/companies/{company.id}/", {"contact_name": "越权修改"}, format="json",
    )
    store_changed = _client(admin).patch(
        f"/api/stores/{store.id}/", {"address": "新地址"}, format="json",
    )
    store_delete_blocked = _client(admin).delete(f"/api/stores/{store.id}/")
    room_changed = _client(manager).patch(
        f"/api/rooms/{room['id']}/", {"capacity": 10}, format="json",
    )
    room_disabled = _client(manager).patch(
        f"/api/rooms/{room['id']}/", {"status": "disabled"}, format="json",
    )
    room_deleted = _client(manager).delete(f"/api/rooms/{room['id']}/")

    assert company_changed.status_code == 200
    assert company_changed.json()["contact_name"] == "新联系人"
    assert company_forbidden.status_code == 403
    assert store_changed.status_code == 200
    assert store_changed.json()["address"] == "新地址"
    assert store_delete_blocked.status_code == 409
    assert room_changed.status_code == 200
    assert room_changed.json()["capacity"] == 10
    assert room_disabled.status_code == 200
    assert room_deleted.status_code == 204


def test_trainer_can_read_active_stores_and_rooms_but_cannot_mutate():
    company = _company("教练范围公司")
    store = Store.objects.create(company=company, name="可见门店", address="地址")
    Room.objects.create(store=store, name="可见教室", capacity=8)
    trainer = UserAccount.objects.create_user(
        mobile="13831000009", password=PASSWORD, name="教练",
        platform_role=UserAccount.PlatformRole.TRAINER,
        company=company, primary_store=store,
    )
    client = _client(trainer)

    assert client.get("/api/stores/").status_code == 200
    assert client.get("/api/rooms/").status_code == 200
    assert client.post(
        "/api/rooms/", {"store_id": store.id, "name": "越权", "capacity": 2}, format="json",
    ).status_code == 403
