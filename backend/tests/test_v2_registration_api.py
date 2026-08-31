from datetime import timedelta
import uuid

import pytest
from django.contrib.auth.hashers import check_password
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import UserAccount
from apps.people.models import (
    MembershipEntitlementChange,
    StudentProfile,
    StudentRegistrationApplication,
)
from apps.venues.models import Company, Store, default_weekly_business_hours


pytestmark = pytest.mark.django_db
PASSWORD = "V2-Registration-Password-42!"


def _company_store(name="注册测试"):
    today = timezone.localdate()
    company = Company.objects.create(
        name=name,
        registration_slug=f"registration-{uuid.uuid4().hex[:12]}",
        contact_name="联系人",
        contact_mobile="13870000000",
        contract_starts_on=today - timedelta(days=1),
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    store = Store.objects.create(
        company=company,
        name="主门店",
        address="测试地址",
        weekly_business_hours=default_weekly_business_hours(),
        status=Store.Status.ACTIVE,
    )
    return company, store


def _account(*, mobile, role, company=None, store=None):
    return UserAccount.objects.create_user(
        mobile=mobile,
        password=PASSWORD,
        name=role,
        platform_role=role,
        company=company,
        primary_store=store,
        status=UserAccount.Status.ACTIVE,
    )


def _client(account=None):
    client = APIClient()
    if account:
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(account).access_token}")
    return client


def _submit(company, store, *, mobile="13871000001"):
    return _client().post(
        "/api/registration-applications/",
        {
            "registration_slug": company.registration_slug,
            "home_store_id": store.id,
            "name": "申请学员",
            "mobile": mobile,
            "password": PASSWORD,
        },
        format="json",
    )


def test_public_entry_submission_and_credentialed_result_create_no_partial_identity():
    company, store = _company_store()
    disabled = Store.objects.create(
        company=company, name="停用门店", address="无",
        weekly_business_hours=default_weekly_business_hours(), status=Store.Status.DISABLED,
    )

    entry = _client().get(f"/api/registration-entries/{company.registration_slug}/")
    submitted = _submit(company, store)

    assert entry.status_code == 200
    assert entry.json()["stores"] == [{"id": str(store.id), "name": store.name}]
    assert str(disabled.id) not in {item["id"] for item in entry.json()["stores"]}
    assert submitted.status_code == 202
    token = submitted.json()["tracking_token"]
    application = StudentRegistrationApplication.objects.get(id=submitted.json()["id"])
    assert application.status == StudentRegistrationApplication.Status.PENDING
    assert application.password_hash and check_password(PASSWORD, application.password_hash)
    assert not UserAccount.objects.filter(mobile=application.mobile).exists()
    assert not StudentProfile.objects.filter(account__mobile=application.mobile).exists()

    result = _client().get(
        f"/api/registration-applications/{application.id}/result/",
        HTTP_X_REGISTRATION_TOKEN=token,
    )
    denied = _client().get(
        f"/api/registration-applications/{application.id}/result/",
        HTTP_X_REGISTRATION_TOKEN="wrong-token",
    )
    duplicate = _submit(company, store)
    assert result.status_code == 200
    assert result.json()["status"] == "pending"
    assert result.json()["can_login"] is False
    assert denied.status_code == 404
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "registration_already_pending"


def test_registration_state_database_constraint_rejects_a_pending_row_without_password_hash():
    company, store = _company_store("状态约束")

    with pytest.raises(IntegrityError), transaction.atomic():
        StudentRegistrationApplication.objects.create(
            company=company,
            home_store=store,
            name="不完整申请",
            mobile="13871500001",
            password_hash="",
            tracking_token_hash="a" * 64,
            status=StudentRegistrationApplication.Status.PENDING,
        )


def test_company_admin_approval_atomically_creates_student_entitlement_audit_and_login():
    company, store = _company_store("批准测试")
    admin = _account(
        mobile="13872000001", role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )
    trainer = _account(
        mobile="13872000002", role=UserAccount.PlatformRole.TRAINER, company=company,
    )
    submitted = _submit(company, store, mobile="13872000003")
    application_id = submitted.json()["id"]
    token = submitted.json()["tracking_token"]
    today = timezone.localdate()

    approved = _client(admin).post(
        f"/api/registration-applications/{application_id}/approve/",
        {
            "membership_kind": "count",
            "membership_starts_on": str(today),
            "membership_expires_on": str(today + timedelta(days=90)),
            "membership_balance": 12,
            "primary_trainer_id": trainer.id,
        },
        format="json",
    )

    assert approved.status_code == 200
    application = StudentRegistrationApplication.objects.get(id=application_id)
    assert application.status == StudentRegistrationApplication.Status.APPROVED
    assert application.password_hash == ""
    assert application.created_student is not None
    assert application.created_student.primary_trainer == trainer
    assert application.created_student.membership_entitlement.balance == 12
    assert MembershipEntitlementChange.objects.filter(
        entitlement=application.created_student.membership_entitlement,
        kind=MembershipEntitlementChange.Kind.CREATE,
        actor=admin,
    ).count() == 1
    login = _client().post(
        "/api/auth/login/", {"mobile": "13872000003", "password": PASSWORD}, format="json"
    )
    assert login.status_code == 200
    result = _client().get(
        f"/api/registration-applications/{application_id}/result/",
        HTTP_X_REGISTRATION_TOKEN=token,
    )
    assert result.json()["status"] == "approved"
    assert result.json()["can_login"] is True

    repeated = _client(admin).post(
        f"/api/registration-applications/{application_id}/approve/",
        {
            "membership_kind": "count",
            "membership_starts_on": str(today),
            "membership_expires_on": str(today + timedelta(days=90)),
            "membership_balance": 12,
        },
        format="json",
    )
    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "registration_already_reviewed"
    assert UserAccount.objects.filter(mobile="13872000003").count() == 1


def test_store_manager_rejection_is_scoped_terminal_and_clears_password_hash():
    company, store = _company_store("拒绝测试")
    other_store = Store.objects.create(
        company=company, name="其他门店", address="测试",
        weekly_business_hours=default_weekly_business_hours(), status=Store.Status.ACTIVE,
    )
    manager = _account(
        mobile="13873000001", role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company, store=store,
    )
    wrong_manager = _account(
        mobile="13873000002", role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company, store=other_store,
    )
    submitted = _submit(company, store, mobile="13873000003")
    application_id = submitted.json()["id"]
    token = submitted.json()["tracking_token"]

    assert _client(wrong_manager).post(
        f"/api/registration-applications/{application_id}/reject/",
        {"reason": "无权限"}, format="json",
    ).status_code == 403
    rejected = _client(manager).post(
        f"/api/registration-applications/{application_id}/reject/",
        {"reason": "资料无法核验"}, format="json",
    )
    assert rejected.status_code == 200
    application = StudentRegistrationApplication.objects.get(id=application_id)
    assert application.status == StudentRegistrationApplication.Status.REJECTED
    assert application.password_hash == ""
    assert application.rejection_reason == "资料无法核验"
    assert application.created_student_id is None
    assert not UserAccount.objects.filter(mobile="13873000003").exists()
    result = _client().get(
        f"/api/registration-applications/{application_id}/result/",
        HTTP_X_REGISTRATION_TOKEN=token,
    )
    assert result.json()["rejection_reason"] == "资料无法核验"


def test_review_list_scope_and_invalid_approval_roll_back_without_partial_data():
    company, store = _company_store("范围测试")
    admin = _account(
        mobile="13874000001", role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )
    super_admin = _account(
        mobile="13874000002", role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    trainer = _account(
        mobile="13874000003", role=UserAccount.PlatformRole.TRAINER, company=company,
    )
    submitted = _submit(company, store, mobile="13874000004")
    application_id = submitted.json()["id"]
    today = timezone.localdate()

    assert _client(admin).get("/api/registration-applications/?status=pending").status_code == 200
    assert _client(super_admin).get("/api/registration-applications/").status_code == 200
    assert _client(trainer).get("/api/registration-applications/").status_code == 403
    assert _client(super_admin).post(
        f"/api/registration-applications/{application_id}/reject/",
        {"reason": "平台只读"}, format="json",
    ).status_code == 403

    invalid = _client(admin).post(
        f"/api/registration-applications/{application_id}/approve/",
        {
            "membership_kind": "month",
            "membership_starts_on": str(today + timedelta(days=5)),
            "membership_expires_on": str(today),
            "membership_balance": 1,
        },
        format="json",
    )
    assert invalid.status_code == 400
    assert StudentRegistrationApplication.objects.get(id=application_id).status == "pending"
    assert not UserAccount.objects.filter(mobile="13874000004").exists()
