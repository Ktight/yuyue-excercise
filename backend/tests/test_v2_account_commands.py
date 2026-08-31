from datetime import timedelta

import pytest
from django.utils import timezone

from application.commands.accounts import create_v2_account
from application.errors import ValidationError
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, MembershipEntitlementChange, StudentProfile
from apps.venues.models import Company, Store


pytestmark = pytest.mark.django_db


def identity_scope():
    today = timezone.localdate()
    company = Company.objects.create(
        name="V2 账号公司",
        contact_name="负责人",
        contact_mobile="13800000000",
        contract_starts_on=today - timedelta(days=1),
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    store = Store.objects.create(company=company, name="一店", address="地址")
    super_admin = UserAccount.objects.create_user(
        mobile="13820000000",
        password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    return super_admin, company, store


def test_v2_account_requires_a_non_blank_name():
    actor, company, store = identity_scope()

    with pytest.raises(ValidationError) as exc:
        create_v2_account(
            actor_account_id=actor.id,
            mobile="13820000001",
            password="Strong-test-password-42",
            name="   ",
            platform_role=UserAccount.PlatformRole.TRAINER,
            company_id=company.id,
            primary_store_id=store.id,
        )
    assert exc.value.code == "account_name_required"


def test_student_account_profile_and_membership_are_created_atomically():
    actor, company, store = identity_scope()
    today = timezone.localdate()

    account = create_v2_account(
        actor_account_id=actor.id,
        mobile="13820000002",
        password="Strong-test-password-42",
        name="学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company_id=company.id,
        primary_store_id=store.id,
        membership_kind=MembershipEntitlement.Kind.COUNT,
        membership_starts_on=today,
        membership_expires_on=today + timedelta(days=30),
        membership_balance=12,
    )

    profile = StudentProfile.objects.get(account=account)
    entitlement = MembershipEntitlement.objects.get(student=profile)
    assert profile.company_id == company.id
    assert profile.home_store_id == store.id
    assert entitlement.company_id == company.id
    assert entitlement.kind == MembershipEntitlement.Kind.COUNT
    assert entitlement.balance == 12
    assert MembershipEntitlementChange.objects.filter(
        entitlement=entitlement, kind=MembershipEntitlementChange.Kind.CREATE,
    ).count() == 1


def test_non_student_account_rejects_membership_fields_without_creating_an_account():
    actor, company, store = identity_scope()

    with pytest.raises(ValidationError) as exc:
        create_v2_account(
            actor_account_id=actor.id,
            mobile="13820000003",
            password="Strong-test-password-42",
            name="训练师",
            platform_role=UserAccount.PlatformRole.TRAINER,
            company_id=company.id,
            primary_store_id=store.id,
            membership_balance=10,
        )

    assert exc.value.details == {"field": "membership_kind", "code": "student_only"}
    assert not UserAccount.objects.filter(mobile="13820000003").exists()
