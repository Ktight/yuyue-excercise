from collections.abc import Collection
from datetime import date

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.accounts.policies import account_is_active, can_manage_accounts
from apps.accounts.rules import ROLE_CODES, role_combination_is_valid
from apps.accounts.selectors import locked_accounts, locked_role, locked_roles
from apps.people.models import (
    Coach, Member, MembershipEntitlement, MembershipEntitlementChange, StudentProfile,
)
from apps.people.selectors import locked_coaches, locked_members
from apps.venues.models import Company, Store


def _locked_accounts(*account_ids: int) -> dict[int, UserAccount]:
    return {
        account.id: account
        for account in locked_accounts(account_ids=account_ids)
    }


def _locked_role(code: str) -> Role:
    role = locked_role(code=code)
    if role is None:
        raise NotFoundError(details={"resource": "role", "code": code}) from None
    return role


def _is_mobile_unique_conflict(exc: IntegrityError) -> bool:
    cause = exc.__cause__
    constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
    if constraint_name == "accounts_useraccount_mobile_key":
        return True
    return "UNIQUE constraint failed: accounts_useraccount.mobile" in str(exc)


def _role_codes(account: UserAccount) -> set[str]:
    return set(account.roles.values_list("code", flat=True))


@transaction.atomic
def create_v2_account(
    *,
    actor_account_id: int,
    mobile: str,
    password: str,
    name: str,
    platform_role: str,
    company_id: int | None = None,
    primary_store_id: int | None = None,
    status: str = UserAccount.Status.ACTIVE,
    membership_kind: str | None = None,
    membership_starts_on: date | None = None,
    membership_expires_on: date | None = None,
    membership_balance: int = 0,
) -> UserAccount:
    """Create an account using the single-role, tenant-scoped V2 identity model."""

    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if platform_role not in UserAccount.PlatformRole.values:
        raise ValidationError(details={"field": "platform_role", "code": "invalid_choice"})
    if status not in UserAccount.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        pass
    elif actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        if company_id != actor.company_id or platform_role in [
            UserAccount.PlatformRole.SUPER_ADMIN,
            UserAccount.PlatformRole.COMPANY_ADMIN,
        ]:
            raise PermissionDenied()
    elif actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        if (
            company_id != actor.company_id
            or primary_store_id != actor.primary_store_id
            or platform_role not in [
                UserAccount.PlatformRole.TRAINER,
                UserAccount.PlatformRole.STUDENT,
            ]
        ):
            raise PermissionDenied()
    else:
        raise PermissionDenied()

    company = None
    primary_store = None
    if platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        if company_id is not None or primary_store_id is not None:
            raise ValidationError(details={"field": "company_id", "code": "super_admin_has_no_tenant"})
    else:
        company = Company.objects.select_for_update().filter(id=company_id).first()
        if company is None:
            raise NotFoundError(details={"resource": "company", "id": company_id})
        if primary_store_id is not None:
            primary_store = Store.objects.select_for_update().filter(id=primary_store_id).first()
            if primary_store is None:
                raise NotFoundError(details={"resource": "store", "id": primary_store_id})
            if primary_store.company_id != company.id:
                raise ValidationError(details={"field": "primary_store_id", "code": "store_company_mismatch"})
        if platform_role == UserAccount.PlatformRole.STORE_MANAGER and primary_store is None:
            raise ValidationError(details={"field": "primary_store_id", "code": "required"})
        if platform_role == UserAccount.PlatformRole.STUDENT and primary_store is None:
            raise ValidationError(details={"field": "primary_store_id", "code": "student_home_store_required"})

    if platform_role == UserAccount.PlatformRole.STUDENT:
        today = date.today()
        if company.status != Company.Status.ACTIVE or not (company.contract_starts_on <= today <= company.contract_ends_on):
            raise ConflictError(code="company_not_operational", message="公司未启用或合同不在有效期内。")
        if membership_kind not in MembershipEntitlement.Kind.values:
            raise ValidationError(details={"field": "membership_kind", "code": "invalid_choice"})
        if membership_starts_on is None or membership_expires_on is None:
            raise ValidationError(details={"field": "membership_period", "code": "required"})
        if membership_starts_on > membership_expires_on:
            raise ValidationError(details={"field": "membership_period", "code": "invalid_order"})
        if membership_balance < 0:
            raise ValidationError(details={"field": "membership_balance", "code": "nonnegative"})
        if (
            membership_kind in [
                MembershipEntitlement.Kind.MONTH,
                MembershipEntitlement.Kind.QUARTER,
                MembershipEntitlement.Kind.YEAR,
            ]
            and membership_balance != 0
        ):
            raise ValidationError(details={"field": "membership_balance", "code": "period_membership_zero"})
    elif (
        any(value is not None for value in [membership_kind, membership_starts_on, membership_expires_on])
        or membership_balance != 0
    ):
        raise ValidationError(details={"field": "membership_kind", "code": "student_only"})

    normalized_mobile = mobile.strip()
    if not normalized_mobile:
        raise ValidationError(details={"field": "mobile", "code": "required"})
    normalized_name = name.strip()
    if not normalized_name:
        raise ValidationError(code="account_name_required", details={"field": "name", "code": "required"})
    account = UserAccount(
        mobile=normalized_mobile,
        name=normalized_name,
        platform_role=platform_role,
        company=company,
        primary_store=primary_store,
        status=status,
    )
    try:
        validate_password(password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(details={"fields": {"password": [
            {"code": "invalid_password", "message": message} for message in exc.messages
        ]}}) from None
    account.set_password(password)
    try:
        with transaction.atomic():
            account.save()
    except IntegrityError as exc:
        if not _is_mobile_unique_conflict(exc):
            raise
        raise ConflictError(code="account_mobile_conflict", message="手机号已被使用。") from None
    if platform_role == UserAccount.PlatformRole.STUDENT:
        profile = StudentProfile.objects.create(
            company=company,
            account=account,
            home_store=primary_store,
        )
        entitlement = MembershipEntitlement.objects.create(
            company=company,
            student=profile,
            kind=membership_kind,
            starts_on=membership_starts_on,
            expires_on=membership_expires_on,
            balance=membership_balance,
        )
        MembershipEntitlementChange.objects.create(
            company=company,
            entitlement=entitlement,
            kind=MembershipEntitlementChange.Kind.CREATE,
            before_snapshot=None,
            after_snapshot={
                "kind": entitlement.kind,
                "starts_on": entitlement.starts_on.isoformat(),
                "expires_on": entitlement.expires_on.isoformat(),
                "balance": entitlement.balance,
            },
            reason="创建学员账号时建立初始会员权益。",
            actor=actor,
        )
    return account


def _authorize_owner(accounts: dict[int, UserAccount], actor_id: int) -> UserAccount:
    actor = accounts.get(actor_id)
    if actor is None:
        raise PermissionDenied()
    if not account_is_active(status=actor.status) or not can_manage_accounts(role_codes=_role_codes(actor)):
        raise PermissionDenied()
    return actor


def _target(accounts: dict[int, UserAccount], account_id: int) -> UserAccount:
    target = accounts.get(account_id)
    if target is None:
        raise NotFoundError(details={"resource": "account", "id": account_id})
    return target


def _validate_codes(role_codes: Collection[str]) -> tuple[str, ...]:
    codes = tuple(sorted(set(role_codes)))
    if not role_combination_is_valid(role_codes=codes):
        raise ValidationError(details={"field": "role_codes", "code": "invalid_role_combination"})
    return codes


def _protect_last_active_owner(target: UserAccount, resulting_status: str, resulting_roles: set[str]) -> None:
    if target.status != UserAccount.Status.ACTIVE or Role.Code.OWNER not in _role_codes(target):
        return
    if resulting_status == UserAccount.Status.ACTIVE and Role.Code.OWNER in resulting_roles:
        return
    other_exists = UserAccount.objects.filter(status=UserAccount.Status.ACTIVE, account_roles__role__code=Role.Code.OWNER).exclude(id=target.id).exists()
    if not other_exists:
        raise ConflictError(code="last_active_owner", message="系统必须保留至少一个正常老板账号。")


@transaction.atomic
def create_account(*, actor_account_id: int, mobile: str, password: str, role_codes: Collection[str], status: str = UserAccount.Status.ACTIVE) -> UserAccount:
    accounts = _locked_accounts(actor_account_id)
    _authorize_owner(accounts, actor_account_id)
    codes = _validate_codes(role_codes)
    if status not in UserAccount.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    roles = locked_roles(codes=codes)
    if {role.code for role in roles} != set(codes):
        raise NotFoundError(details={"resource": "role"})
    normalized_mobile = mobile.strip()
    if not normalized_mobile:
        raise ValidationError(details={"field": "mobile", "code": "required"})
    account = UserAccount(mobile=normalized_mobile, status=status)
    try:
        validate_password(password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(details={"fields": {"password": [{"code": "invalid_password", "message": message} for message in exc.messages]}}) from None
    account.set_password(password)
    try:
        with transaction.atomic():
            account.save()
    except IntegrityError as exc:
        if not _is_mobile_unique_conflict(exc):
            raise
        raise ConflictError(code="account_mobile_conflict", message="手机号已被使用。") from None
    AccountRole.objects.bulk_create([AccountRole(account=account, role=role) for role in roles])
    return account


@transaction.atomic
def set_account_status(*, actor_account_id: int, account_id: int, status: str) -> UserAccount:
    accounts = _locked_accounts(actor_account_id, account_id)
    _authorize_owner(accounts, actor_account_id)
    target = _target(accounts, account_id)
    if status not in UserAccount.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    if target.status == status:
        raise ConflictError(code="account_status_unchanged", message="账号已经是请求的状态。")
    roles = _role_codes(target)
    if Role.Code.OWNER in roles and target.status == UserAccount.Status.ACTIVE and status != UserAccount.Status.ACTIVE:
        _locked_role(Role.Code.OWNER)
    _protect_last_active_owner(target, status, roles)
    target.status = status
    target.save(update_fields=["status", "updated_at"])
    return target


@transaction.atomic
def add_account_role(*, actor_account_id: int, account_id: int, role_code: str) -> UserAccount:
    accounts = _locked_accounts(actor_account_id, account_id)
    _authorize_owner(accounts, actor_account_id)
    target = _target(accounts, account_id)
    if role_code not in ROLE_CODES:
        raise NotFoundError(details={"resource": "role", "code": role_code})
    role = _locked_role(role_code)
    current = _role_codes(target)
    if role_code in current:
        raise ConflictError(code="role_already_assigned", message="账号已具有该角色。")
    if not role_combination_is_valid(role_codes=current | {role_code}):
        raise ConflictError(code="invalid_role_combination", message="该角色组合不受支持。")
    AccountRole.objects.create(account=target, role=role)
    return target


@transaction.atomic
def remove_account_role(*, actor_account_id: int, account_id: int, role_code: str) -> UserAccount:
    accounts = _locked_accounts(actor_account_id, account_id)
    _authorize_owner(accounts, actor_account_id)
    target = _target(accounts, account_id)
    role = _locked_role(role_code)
    current = _role_codes(target)
    if role_code not in current:
        raise ConflictError(code="role_not_assigned", message="账号不具有该角色。")
    resulting = current - {role_code}
    if role_code == Role.Code.COACH and locked_coaches(
        coach_ids=Coach.objects.filter(account_id=target.id).values_list("id", flat=True)
    ):
        raise ConflictError(code="profile_must_be_unbound", message="移除教练角色前必须先解除教练档案绑定。")
    if role_code == Role.Code.MEMBER and locked_members(
        member_ids=Member.objects.filter(account_id=target.id).values_list("id", flat=True)
    ):
        raise ConflictError(code="profile_must_be_unbound", message="移除会员角色前必须先解除会员档案绑定。")
    if not role_combination_is_valid(role_codes=resulting):
        raise ConflictError(code="account_requires_role", message="账号必须至少保留一个角色。")
    if role_code == Role.Code.OWNER and target.status == UserAccount.Status.ACTIVE:
        _protect_last_active_owner(target, target.status, resulting)
    AccountRole.objects.get(account=target, role=role).delete()
    return target


def _profile_model(role_code: str):
    if role_code == Role.Code.COACH:
        return Coach
    if role_code == Role.Code.MEMBER:
        return Member
    raise ValidationError(details={"field": "role_code", "code": "profile_role_required"})


def _bind_profile(*, actor_account_id: int, account_id: int, role_code: str, profile_id: int) -> UserAccount:
    accounts = _locked_accounts(actor_account_id, account_id)
    _authorize_owner(accounts, actor_account_id)
    target = _target(accounts, account_id)
    _locked_role(role_code)
    model = _profile_model(role_code)
    try:
        profiles = locked_coaches(coach_ids=[profile_id]) if model is Coach else locked_members(member_ids=[profile_id])
        profile = profiles[0]
    except IndexError:
        raise NotFoundError(details={"resource": f"{role_code}_profile", "id": profile_id}) from None
    if role_code not in _role_codes(target):
        raise ConflictError(code="profile_role_required", message="绑定档案前账号必须具有对应角色。")
    if profile.account_id is not None:
        raise ConflictError(code="profile_already_bound", message="档案已绑定账号。")
    if model.objects.filter(account_id=target.id).exclude(id=profile.id).exists():
        raise ConflictError(code="account_profile_already_bound", message="账号已绑定同类档案。")
    profile.account = target
    profile.save(update_fields=["account", "updated_at"])
    return target


def _unbind_profile(*, actor_account_id: int, account_id: int, role_code: str, profile_id: int) -> UserAccount:
    accounts = _locked_accounts(actor_account_id, account_id)
    _authorize_owner(accounts, actor_account_id)
    target = _target(accounts, account_id)
    _locked_role(role_code)
    model = _profile_model(role_code)
    try:
        profiles = locked_coaches(coach_ids=[profile_id]) if model is Coach else locked_members(member_ids=[profile_id])
        profile = profiles[0]
    except IndexError:
        raise NotFoundError(details={"resource": f"{role_code}_profile", "id": profile_id}) from None
    if profile.account_id != target.id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")
    profile.account = None
    profile.save(update_fields=["account", "updated_at"])
    return target


@transaction.atomic
def bind_coach_profile(*, actor_account_id: int, account_id: int, profile_id: int) -> UserAccount:
    return _bind_profile(actor_account_id=actor_account_id, account_id=account_id, role_code=Role.Code.COACH, profile_id=profile_id)


@transaction.atomic
def unbind_coach_profile(*, actor_account_id: int, account_id: int, profile_id: int) -> UserAccount:
    return _unbind_profile(actor_account_id=actor_account_id, account_id=account_id, role_code=Role.Code.COACH, profile_id=profile_id)


@transaction.atomic
def bind_member_profile(*, actor_account_id: int, account_id: int, profile_id: int) -> UserAccount:
    return _bind_profile(actor_account_id=actor_account_id, account_id=account_id, role_code=Role.Code.MEMBER, profile_id=profile_id)


@transaction.atomic
def unbind_member_profile(*, actor_account_id: int, account_id: int, profile_id: int) -> UserAccount:
    return _unbind_profile(actor_account_id=actor_account_id, account_id=account_id, role_code=Role.Code.MEMBER, profile_id=profile_id)
