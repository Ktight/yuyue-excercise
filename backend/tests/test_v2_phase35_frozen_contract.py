from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from application.commands.students import create_student
from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlementChange
from apps.venues.models import Company, Store
from interfaces.api.v2.authentication import TenantJWTAuthentication


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _company(name: str, *, active: bool = True) -> Company:
    today = timezone.localdate()
    return Company.objects.create(
        name=name,
        contact_name="联系人",
        contact_mobile="13800000000",
        contract_starts_on=today,
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE if active else Company.Status.DISABLED,
    )


def _user(mobile: str, role: str, *, company=None, store=None) -> UserAccount:
    return UserAccount.objects.create_user(
        mobile=mobile,
        password=PASSWORD,
        name=role,
        platform_role=role,
        company=company,
        primary_store=store,
    )


def _client(user: UserAccount) -> APIClient:
    client = APIClient()
    token = client.post("/api/token/", {"mobile": user.mobile, "password": PASSWORD}, format="json")
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.json()['access']}")
    return client


def _student_payload(mobile: str, store: Store) -> dict:
    today = timezone.localdate()
    return {
        "mobile": mobile,
        "password": PASSWORD,
        "name": "学员",
        "home_store_id": store.id,
        "membership_kind": "count",
        "membership_starts_on": str(today),
        "membership_expires_on": str(today + timedelta(days=30)),
        "membership_balance": 10,
    }


def test_company_starts_disabled_and_activation_requires_admin_and_contract():
    super_admin = _user("13836000001", UserAccount.PlatformRole.SUPER_ADMIN)
    today = timezone.localdate()
    client = _client(super_admin)
    created = client.post(
        "/api/companies/",
        {
            "name": "安全启用公司",
            "registration_slug": "safe-company",
            "contact_name": "联系人",
            "contact_mobile": "13800000000",
            "contract_starts_on": str(today),
            "contract_ends_on": str(today + timedelta(days=30)),
        },
        format="json",
    )
    company_id = created.json()["id"]

    without_admin = client.patch(f"/api/companies/{company_id}/", {"status": "active"}, format="json")
    company = Company.objects.get(id=company_id)
    _user("13836000002", UserAccount.PlatformRole.COMPANY_ADMIN, company=company)
    activated = client.patch(f"/api/companies/{company_id}/", {"status": "active"}, format="json")
    disabled = client.patch(f"/api/companies/{company_id}/", {"status": "disabled"}, format="json")
    cannot_delete_ever_active = client.delete(f"/api/companies/{company_id}/")

    assert created.status_code == 201
    assert created.json()["status"] == "disabled"
    assert without_admin.status_code == 409
    assert activated.status_code == 200
    assert activated.json()["first_activated_at"] is not None
    assert disabled.status_code == 200
    assert cannot_delete_ever_active.status_code == 409


def test_company_registration_slug_cannot_change_after_creation():
    company = _company("标识不可变公司")
    original_slug = company.registration_slug
    company.registration_slug = "changed-slug"

    with pytest.raises(DjangoValidationError):
        company.save()

    company.refresh_from_db()
    assert company.registration_slug == original_slug


def test_jwt_authentication_binds_server_derived_tenant_context():
    company = _company("JWT 租户公司")
    admin = _user("13836000003", UserAccount.PlatformRole.COMPANY_ADMIN, company=company)

    class TenantEchoView(APIView):
        authentication_classes = [TenantJWTAuthentication]
        permission_classes = [IsAuthenticated]

        def get(self, request):
            return Response({"company_id": request.company_id})

    token = str(RefreshToken.for_user(admin).access_token)
    request = APIRequestFactory().get("/tenant-echo", HTTP_AUTHORIZATION=f"Bearer {token}")
    response = TenantEchoView.as_view()(request)

    assert response.status_code == 200
    assert response.data == {"company_id": company.id}


def test_store_rejects_invalid_structured_business_hours():
    company = _company("营业时段公司")
    admin = _user("13836000004", UserAccount.PlatformRole.COMPANY_ADMIN, company=company)
    invalid = {day: [] for day in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")}
    invalid["mon"] = [
        {"start": "10:00", "end": "12:00"},
        {"start": "11:00", "end": "13:00"},
    ]

    response = _client(admin).post(
        "/api/stores/",
        {"name": "错误营业店", "address": "地址", "weekly_business_hours": invalid},
        format="json",
    )

    assert response.status_code == 400
    assert not Store.objects.filter(name="错误营业店").exists()


def test_trainer_home_store_controls_direct_student_creation_but_is_optional():
    company = _company("跨门店训练师公司")
    first = Store.objects.create(company=company, name="一店", address="地址")
    second = Store.objects.create(company=company, name="二店", address="地址")
    scoped = _user("13836000005", UserAccount.PlatformRole.TRAINER, company=company, store=first)
    cross_store = _user("13836000006", UserAccount.PlatformRole.TRAINER, company=company)

    with pytest.raises(PermissionDenied):
        create_student(actor_account_id=scoped.id, **_student_payload("13836000007", second), company_id=None, primary_trainer_id=None, gender="unspecified", birth_date=None, emergency_contact="", health_notes="", injury_history="", contraindications="", training_goal="", preferred_style="")

    created = _client(cross_store).post("/api/students/", _student_payload("13836000008", second), format="json")

    assert created.status_code == 201
    assert created.json()["home_store"]["id"] == str(second.id)
    assert created.json()["primary_trainer"]["id"] == str(cross_store.id)


def test_student_cannot_edit_professional_health_fields_and_membership_requires_audit_reason():
    company = _company("字段边界公司")
    store = Store.objects.create(company=company, name="本店", address="地址")
    trainer = _user("13836000009", UserAccount.PlatformRole.TRAINER, company=company, store=store)
    created = _client(trainer).post("/api/students/", _student_payload("13836000010", store), format="json")
    student_id = created.json()["id"]
    student_account = UserAccount.objects.get(id=created.json()["account"]["id"])
    admin = _user("13836000011", UserAccount.PlatformRole.COMPANY_ADMIN, company=company)

    forbidden_health = _client(student_account).patch(
        f"/api/students/{student_id}/", {"injury_history": "自行覆盖"}, format="json",
    )
    allowed_profile = _client(student_account).patch(
        f"/api/students/{student_id}/", {"gender": "female", "training_goal": "增强核心"}, format="json",
    )
    missing_reason = _client(admin).patch(
        f"/api/students/{student_id}/", {"membership_balance": 12}, format="json",
    )
    audited = _client(admin).patch(
        f"/api/students/{student_id}/",
        {
            "membership_balance": 12,
            "membership_change_type": "balance_correction",
            "membership_change_reason": "核对纸质余额后更正",
        },
        format="json",
    )
    history = _client(student_account).get(f"/api/students/{student_id}/membership-changes/")

    assert forbidden_health.status_code == 403
    assert allowed_profile.status_code == 200
    assert missing_reason.status_code == 400
    assert audited.status_code == 200
    assert history.status_code == 200
    assert [item["kind"] for item in history.json()["results"]] == ["create", "balance_correction"]
    change = MembershipEntitlementChange.objects.get(
        entitlement__student_id=student_id,
        kind=MembershipEntitlementChange.Kind.BALANCE_CORRECTION,
    )
    assert change.before_snapshot["balance"] == 10
    assert change.after_snapshot["balance"] == 12
    assert change.reason == "核对纸质余额后更正"


def test_trainer_can_only_correct_assessments_recorded_by_self():
    company = _company("评估记录人公司")
    store = Store.objects.create(company=company, name="本店", address="地址")
    trainer = _user("13836000012", UserAccount.PlatformRole.TRAINER, company=company, store=store)
    admin = _user("13836000013", UserAccount.PlatformRole.COMPANY_ADMIN, company=company)
    student = _client(trainer).post("/api/students/", _student_payload("13836000014", store), format="json").json()
    assessment = _client(admin).post(
        f"/api/students/{student['id']}/assessments/",
        {"assess_date": str(timezone.localdate()), "notes": "管理员记录"},
        format="json",
    )

    trainer_cannot_rewrite = _client(trainer).patch(
        f"/api/students/{student['id']}/assessments/{assessment.json()['id']}/",
        {"notes": "训练师越权修改"},
        format="json",
    )
    admin_can_correct = _client(admin).patch(
        f"/api/students/{student['id']}/assessments/{assessment.json()['id']}/",
        {"notes": "管理员修正"},
        format="json",
    )

    assert assessment.status_code == 201
    assert trainer_cannot_rewrite.status_code == 403
    assert admin_can_correct.status_code == 200
