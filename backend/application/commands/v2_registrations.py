import hashlib
import secrets
from datetime import date

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import UserAccount
from apps.people.models import (
    MembershipEntitlement,
    MembershipEntitlementChange,
    StudentProfile,
    StudentRegistrationApplication,
)
from apps.venues.models import Company, Store


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _field_validation(exc: DjangoValidationError) -> ValidationError:
    messages = exc.message_dict if hasattr(exc, "message_dict") else {"__all__": exc.messages}
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in values]
        for field, values in messages.items()
    }})


def _company_operational(company: Company, *, today: date) -> None:
    if company.status != Company.Status.ACTIVE or not (
        company.contract_starts_on <= today <= company.contract_ends_on
    ):
        raise ConflictError(
            code="company_not_operational",
            message="公司未启用或合同不在有效期内。",
        )


def _entitlement_snapshot(entitlement: MembershipEntitlement) -> dict:
    return {
        "kind": entitlement.kind,
        "starts_on": entitlement.starts_on.isoformat(),
        "expires_on": entitlement.expires_on.isoformat(),
        "balance": entitlement.balance,
    }


@transaction.atomic
def submit_student_registration(
    *, registration_slug: str, home_store_id: int, name: str, mobile: str, password: str,
) -> tuple[StudentRegistrationApplication, str]:
    normalized_name = name.strip()
    normalized_mobile = mobile.strip()
    if not normalized_name:
        raise ValidationError(details={"field": "name", "code": "blank"})
    if not normalized_mobile or not normalized_mobile.lstrip("+").isdigit():
        raise ValidationError(details={"field": "mobile", "code": "invalid_mobile"})

    company = Company.objects.select_for_update().filter(
        registration_slug=registration_slug.strip().lower()
    ).first()
    if company is None:
        raise NotFoundError(details={"resource": "registration_entry"})
    _company_operational(company, today=timezone.localdate())
    store = Store.objects.select_for_update().filter(id=home_store_id).first()
    if store is None or store.company_id != company.id:
        raise NotFoundError(details={"resource": "store", "id": home_store_id})
    if store.status != Store.Status.ACTIVE:
        raise ConflictError(code="home_store_disabled", message="申请主门店未启用。")

    candidate = UserAccount(mobile=normalized_mobile, name=normalized_name)
    try:
        validate_password(password, user=candidate)
    except DjangoValidationError as exc:
        raise ValidationError(details={"fields": {"password": [
            {"code": "invalid_password", "message": message} for message in exc.messages
        ]}}) from None

    if UserAccount.objects.filter(mobile=normalized_mobile).exists():
        raise ConflictError(code="account_already_exists", message="该手机号已经注册。")
    if StudentRegistrationApplication.objects.filter(
        mobile=normalized_mobile, status=StudentRegistrationApplication.Status.PENDING,
    ).exists():
        raise ConflictError(
            code="registration_already_pending", message="该手机号已有待审核申请。"
        )

    tracking_token = secrets.token_urlsafe(32)
    candidate.set_password(password)
    application = StudentRegistrationApplication(
        company=company,
        home_store=store,
        name=normalized_name,
        mobile=normalized_mobile,
        password_hash=candidate.password,
        tracking_token_hash=_token_hash(tracking_token),
    )
    try:
        with transaction.atomic():
            application.full_clean(validate_unique=False)
            application.save()
    except DjangoValidationError as exc:
        raise _field_validation(exc) from None
    except IntegrityError:
        if StudentRegistrationApplication.objects.filter(
            mobile=normalized_mobile, status=StudentRegistrationApplication.Status.PENDING,
        ).exists():
            raise ConflictError(
                code="registration_already_pending", message="该手机号已有待审核申请。"
            ) from None
        raise
    return application, tracking_token


def get_registration_result(
    *, application_id: int, tracking_token: str,
) -> StudentRegistrationApplication:
    if not tracking_token:
        raise NotFoundError(details={"resource": "student_registration_application"})
    application = StudentRegistrationApplication.objects.filter(
        id=application_id, tracking_token_hash=_token_hash(tracking_token)
    ).first()
    if application is None:
        raise NotFoundError(details={"resource": "student_registration_application"})
    return application


def _review_scope(*, actor: UserAccount, application: StudentRegistrationApplication) -> None:
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if (
        actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN
        and actor.company_id == application.company_id
    ):
        return
    if (
        actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER
        and actor.company_id == application.company_id
        and actor.primary_store_id == application.home_store_id
    ):
        return
    raise PermissionDenied()


def _validate_entitlement(
    *, kind: str, starts_on: date, expires_on: date, balance: int,
) -> None:
    if starts_on > expires_on:
        raise ValidationError(details={"field": "membership_period", "code": "invalid_order"})
    if kind in [
        MembershipEntitlement.Kind.MONTH,
        MembershipEntitlement.Kind.QUARTER,
        MembershipEntitlement.Kind.YEAR,
    ] and balance != 0:
        raise ValidationError(
            details={"field": "membership_balance", "code": "period_membership_zero"}
        )


@transaction.atomic
def approve_student_registration(
    *, actor_account_id: int, application_id: int,
    membership_kind: str, membership_starts_on: date,
    membership_expires_on: date, membership_balance: int,
    primary_trainer_id: int | None,
) -> StudentRegistrationApplication:
    snapshot = StudentRegistrationApplication.objects.filter(id=application_id).only(
        "company_id", "home_store_id"
    ).first()
    if snapshot is None:
        raise NotFoundError(details={"resource": "student_registration_application", "id": application_id})

    company = Company.objects.select_for_update().filter(id=snapshot.company_id).first()
    store = Store.objects.select_for_update().filter(id=snapshot.home_store_id).first()
    application = StudentRegistrationApplication.objects.select_for_update().select_related(
        "company", "home_store"
    ).filter(id=application_id).first()
    if company is None or store is None or application is None:
        raise NotFoundError(details={"resource": "student_registration_application", "id": application_id})
    account_ids = sorted({actor_account_id} | ({primary_trainer_id} if primary_trainer_id else set()))
    accounts = {
        item.id: item for item in UserAccount.objects.select_for_update().filter(id__in=account_ids)
    }
    actor = accounts.get(actor_account_id)
    if actor is None:
        raise PermissionDenied()
    _review_scope(actor=actor, application=application)
    if application.status != StudentRegistrationApplication.Status.PENDING:
        raise ConflictError(code="registration_already_reviewed", message="该注册申请已经审核。")
    _company_operational(company, today=timezone.localdate())
    if store.company_id != company.id or store.status != Store.Status.ACTIVE:
        raise ConflictError(code="home_store_not_operational", message="申请主门店已不可用。")
    if UserAccount.objects.filter(mobile=application.mobile).exists():
        raise ConflictError(code="account_already_exists", message="该手机号已经注册。")
    _validate_entitlement(
        kind=membership_kind,
        starts_on=membership_starts_on,
        expires_on=membership_expires_on,
        balance=membership_balance,
    )

    trainer = accounts.get(primary_trainer_id) if primary_trainer_id else None
    if trainer is not None and (
        trainer.platform_role != UserAccount.PlatformRole.TRAINER
        or trainer.company_id != company.id
        or trainer.status != UserAccount.Status.ACTIVE
    ):
        raise ValidationError(details={"field": "primary_trainer_id", "code": "invalid_trainer"})

    account = UserAccount(
        mobile=application.mobile,
        password=application.password_hash,
        name=application.name,
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company,
        primary_store=store,
        status=UserAccount.Status.ACTIVE,
    )
    profile = StudentProfile(
        company=company,
        account=account,
        home_store=store,
        primary_trainer=trainer,
        status=StudentProfile.Status.ACTIVE,
    )
    entitlement = MembershipEntitlement(
        company=company,
        student=profile,
        kind=membership_kind,
        starts_on=membership_starts_on,
        expires_on=membership_expires_on,
        balance=membership_balance,
    )
    try:
        account.full_clean(validate_unique=False)
        account.save()
        profile.account = account
        profile.full_clean()
        profile.save()
        entitlement.student = profile
        entitlement.full_clean()
        entitlement.save()
        MembershipEntitlementChange.objects.create(
            company=company,
            entitlement=entitlement,
            kind=MembershipEntitlementChange.Kind.CREATE,
            before_snapshot=None,
            after_snapshot=_entitlement_snapshot(entitlement),
            reason="学员注册申请审核通过，建立初始会员权益。",
            actor=actor,
        )
    except DjangoValidationError as exc:
        raise _field_validation(exc) from None
    except IntegrityError:
        raise ConflictError(code="account_already_exists", message="该手机号已经注册。") from None

    application.status = StudentRegistrationApplication.Status.APPROVED
    application.reviewed_by = actor
    application.reviewed_at = timezone.now()
    application.created_student = profile
    application.password_hash = ""
    application.rejection_reason = ""
    application.full_clean()
    application.save(update_fields=[
        "status", "reviewed_by", "reviewed_at", "created_student",
        "password_hash", "rejection_reason", "updated_at",
    ])
    return application


@transaction.atomic
def reject_student_registration(
    *, actor_account_id: int, application_id: int, reason: str,
) -> StudentRegistrationApplication:
    normalized_reason = reason.strip()
    if not normalized_reason:
        raise ValidationError(details={"field": "reason", "code": "required"})
    snapshot = StudentRegistrationApplication.objects.filter(id=application_id).only(
        "company_id", "home_store_id"
    ).first()
    if snapshot is None:
        raise NotFoundError(details={"resource": "student_registration_application", "id": application_id})
    Company.objects.select_for_update().get(id=snapshot.company_id)
    Store.objects.select_for_update().get(id=snapshot.home_store_id)
    application = StudentRegistrationApplication.objects.select_for_update().select_related(
        "company", "home_store"
    ).get(id=application_id)
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None:
        raise PermissionDenied()
    _review_scope(actor=actor, application=application)
    if application.status != StudentRegistrationApplication.Status.PENDING:
        raise ConflictError(code="registration_already_reviewed", message="该注册申请已经审核。")
    application.status = StudentRegistrationApplication.Status.REJECTED
    application.reviewed_by = actor
    application.reviewed_at = timezone.now()
    application.rejection_reason = normalized_reason
    application.password_hash = ""
    application.full_clean()
    application.save(update_fields=[
        "status", "reviewed_by", "reviewed_at", "rejection_reason",
        "password_hash", "updated_at",
    ])
    return application
