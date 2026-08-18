import pytest
from django.contrib.auth.hashers import check_password
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Member, MemberRegistrationApplication


pytestmark = pytest.mark.django_db


def owner_client():
    owner = UserAccount.objects.create_user(
        mobile="13800007100", password="Strong-owner-password-42"
    )
    AccountRole.objects.create(
        account=owner, role=Role.objects.get(code=Role.Code.OWNER)
    )
    client = APIClient()
    client.force_login(owner)
    return client


def test_public_registration_creates_only_a_pending_application_with_a_password_hash():
    response = APIClient().post(
        "/api/v1/member-registration-applications",
        {
            "name": "申请会员",
            "mobile": "13800007101",
            "password": "Strong-member-password-42",
        },
        format="json",
    )

    assert response.status_code == 202
    assert response.json()["data"]["status"] == "pending"
    assert "password" not in response.json()["data"]
    assert "password_hash" not in response.json()["data"]
    application = MemberRegistrationApplication.objects.get()
    assert application.name == "申请会员"
    assert application.mobile == "13800007101"
    assert application.password_hash != "Strong-member-password-42"
    assert check_password("Strong-member-password-42", application.password_hash)
    assert not UserAccount.objects.filter(mobile="13800007101").exists()
    assert not Member.objects.filter(name="申请会员").exists()


def test_duplicate_pending_or_existing_account_mobile_is_rejected():
    client = APIClient()
    payload = {
        "name": "重复申请",
        "mobile": "13800007102",
        "password": "Strong-member-password-42",
    }
    assert client.post("/api/v1/member-registration-applications", payload, format="json").status_code == 202

    duplicate = client.post(
        "/api/v1/member-registration-applications", payload, format="json"
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "registration_already_pending"
    assert MemberRegistrationApplication.objects.filter(mobile=payload["mobile"]).count() == 1

    UserAccount.objects.create_user(
        mobile="13800007103", password="Existing-account-password-42"
    )
    existing = client.post(
        "/api/v1/member-registration-applications",
        {**payload, "mobile": "13800007103"},
        format="json",
    )
    assert existing.status_code == 409
    assert existing.json()["error"]["code"] == "account_already_exists"


def test_owner_can_list_and_approve_once_creating_the_member_account_atomically():
    public = APIClient()
    submitted = public.post(
        "/api/v1/member-registration-applications",
        {
            "name": "待通过会员",
            "mobile": "13800007104",
            "password": "Approved-member-password-42",
        },
        format="json",
    )
    application_id = submitted.json()["data"]["id"]
    owner = owner_client()

    listed = owner.get("/api/v1/member-registration-applications")
    assert listed.status_code == 200
    assert listed.json()["data"][0]["id"] == application_id

    approved = owner.post(
        f"/api/v1/member-registration-applications/{application_id}/approval"
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"
    account = UserAccount.objects.get(mobile="13800007104")
    assert account.check_password("Approved-member-password-42")
    assert set(account.roles.values_list("code", flat=True)) == {Role.Code.MEMBER}
    member = Member.objects.get(account=account)
    assert member.name == "待通过会员"
    assert member.current_coach is None

    repeated = owner.post(
        f"/api/v1/member-registration-applications/{application_id}/approval"
    )
    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "registration_already_reviewed"
    assert UserAccount.objects.filter(mobile="13800007104").count() == 1


def test_owner_rejection_creates_no_account_or_member_and_non_owner_is_denied():
    submitted = APIClient().post(
        "/api/v1/member-registration-applications",
        {
            "name": "待拒绝会员",
            "mobile": "13800007105",
            "password": "Rejected-member-password-42",
        },
        format="json",
    )
    application_id = submitted.json()["data"]["id"]
    member_account = UserAccount.objects.create_user(
        mobile="13800007106", password="Existing-member-password-42"
    )
    AccountRole.objects.create(
        account=member_account, role=Role.objects.get(code=Role.Code.MEMBER)
    )
    non_owner = APIClient()
    non_owner.force_login(member_account)
    assert non_owner.get("/api/v1/member-registration-applications").status_code == 403
    assert non_owner.post(
        f"/api/v1/member-registration-applications/{application_id}/rejection"
    ).status_code == 403

    rejected = owner_client().post(
        f"/api/v1/member-registration-applications/{application_id}/rejection"
    )
    assert rejected.status_code == 200
    assert rejected.json()["data"]["status"] == "rejected"
    assert not UserAccount.objects.filter(mobile="13800007105").exists()
    assert not Member.objects.filter(name="待拒绝会员").exists()
