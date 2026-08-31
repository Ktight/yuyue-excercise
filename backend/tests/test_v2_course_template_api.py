from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserAccount
from apps.training.models import MediaReference
from apps.venues.models import Company


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _company(name: str) -> Company:
    today = timezone.localdate()
    return Company.objects.create(
        name=name, contact_name="联系人", contact_mobile="13800000000",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )


def _user(mobile: str, role: str, company: Company) -> UserAccount:
    return UserAccount.objects.create_user(
        mobile=mobile, password=PASSWORD, name=role,
        platform_role=role, company=company,
    )


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    token = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json").json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def _cover(account: UserAccount) -> str:
    item = MediaReference.objects.create(
        company=account.company,
        uploaded_by=account,
        purpose=MediaReference.Purpose.COURSE_TEMPLATE_COVER,
        storage_key=f"media-references/{account.id:032x}",
        thumbnail_storage_key=f"media-thumbnails/{account.id:032x}",
        original_filename="cover.png",
        content_type="image/png",
        file_size=100,
        thumbnail_file_size=80,
        state=MediaReference.State.AVAILABLE,
    )
    return item.reference


def test_company_admin_creates_template_and_same_company_trainer_can_only_read_it():
    company = _company("课程公司")
    other_company = _company("其他课程公司")
    admin = _user("13832000001", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    trainer = _user("13832000002", UserAccount.PlatformRole.TRAINER, company)
    outsider = _user("13832000003", UserAccount.PlatformRole.TRAINER, other_company)
    cover = _cover(admin)
    payload = {
        "name": "肩颈理疗私教",
        "category": "private",
        "default_duration_minutes": 60,
        "default_capacity": 1,
        "difficulty": "beginner",
        "description": "肩颈舒缓训练",
        "cover": cover,
        "count_cost": 1,
        "stored_value_cost": 8000,
        "status": "active",
    }

    created = _client(admin).post("/api/course-templates/", payload, format="json")
    visible = _client(trainer).get("/api/course-templates/", {"category": "private", "q": "肩颈"})
    forbidden_write = _client(trainer).post("/api/course-templates/", payload | {"name": "越权模板"}, format="json")
    hidden = _client(outsider).get(f"/api/course-templates/{created.json().get('id')}/")

    assert created.status_code == 201
    assert created.json()["company_id"] == str(company.id)
    assert visible.status_code == 200
    assert visible.json()["results"] == [created.json()]
    assert forbidden_write.status_code == 403
    assert hidden.status_code == 404


def test_private_template_rejects_capacity_greater_than_one():
    company = _company("容量公司")
    admin = _user("13832000004", UserAccount.PlatformRole.COMPANY_ADMIN, company)

    response = _client(admin).post(
        "/api/course-templates/",
        {
            "name": "错误私教", "category": "private",
            "default_duration_minutes": 60, "default_capacity": 2,
            "difficulty": "beginner", "count_cost": 1, "stored_value_cost": 8000,
        },
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"]["fields"]["__all__"][0]["code"] == "invalid"


def test_company_admin_updates_and_deletes_template_while_trainer_remains_read_only():
    company = _company("课程生命周期公司")
    admin = _user("13832000005", UserAccount.PlatformRole.COMPANY_ADMIN, company)
    trainer = _user("13832000006", UserAccount.PlatformRole.TRAINER, company)
    payload = {
        "name": "流瑜伽小班", "category": "small_group",
        "default_duration_minutes": 75, "default_capacity": 8,
        "difficulty": "intermediate", "description": "流动练习",
        "count_cost": 2, "stored_value_cost": 12000,
    }
    created = _client(admin).post("/api/course-templates/", payload, format="json")

    changed = _client(admin).patch(
        f"/api/course-templates/{created.json()['id']}/",
        {"name": "进阶流瑜伽小班", "default_capacity": 10}, format="json",
    )
    forbidden = _client(trainer).patch(
        f"/api/course-templates/{created.json()['id']}/", {"name": "越权修改"}, format="json",
    )
    delete_while_active = _client(admin).delete(f"/api/course-templates/{created.json()['id']}/")
    disabled = _client(admin).patch(
        f"/api/course-templates/{created.json()['id']}/", {"status": "disabled"}, format="json",
    )
    deleted = _client(admin).delete(f"/api/course-templates/{created.json()['id']}/")

    assert changed.status_code == 200
    assert changed.json()["name"] == "进阶流瑜伽小班"
    assert changed.json()["default_capacity"] == 10
    assert forbidden.status_code == 403
    assert delete_while_active.status_code == 409
    assert disabled.status_code == 200
    assert deleted.status_code == 204
