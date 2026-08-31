from datetime import date

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.integrity import matches_constraint
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, MembershipEntitlementChange, StudentProfile
from apps.training.models import ClassRecord, TrainingPlan
from apps.venues.models import Company, Store


def _validation(exc: DjangoValidationError) -> ValidationError:
    messages = exc.message_dict if hasattr(exc, "message_dict") else {"__all__": exc.messages}
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in values]
        for field, values in messages.items()
    }})


def _entitlement_snapshot(entitlement: MembershipEntitlement) -> dict:
    return {
        "kind": entitlement.kind,
        "starts_on": entitlement.starts_on.isoformat(),
        "expires_on": entitlement.expires_on.isoformat(),
        "balance": entitlement.balance,
    }


def _record_entitlement_change(*, entitlement, actor, kind, before_snapshot, reason) -> None:
    change = MembershipEntitlementChange(
        company_id=entitlement.company_id,
        entitlement=entitlement,
        kind=kind,
        before_snapshot=before_snapshot,
        after_snapshot=_entitlement_snapshot(entitlement),
        reason=reason.strip(),
        actor=actor,
    )
    change.full_clean()
    change.save()


@transaction.atomic
def create_student(
    *, actor_account_id: int, mobile: str, password: str, name: str,
    company_id: int | None, home_store_id: int, primary_trainer_id: int | None,
    gender: str, birth_date: date | None, emergency_contact: str,
    health_notes: str, injury_history: str, contraindications: str,
    training_goal: str, preferred_style: str,
    membership_kind: str, membership_starts_on: date, membership_expires_on: date,
    membership_balance: int,
) -> StudentProfile:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        target_company_id = company_id
    elif actor.platform_role in [
        UserAccount.PlatformRole.COMPANY_ADMIN,
        UserAccount.PlatformRole.STORE_MANAGER,
        UserAccount.PlatformRole.TRAINER,
    ]:
        if company_id not in (None, actor.company_id):
            raise PermissionDenied()
        target_company_id = actor.company_id
    else:
        raise PermissionDenied()
    company = Company.objects.select_for_update().filter(id=target_company_id).first()
    if company is None:
        raise NotFoundError(details={"resource": "company", "id": target_company_id})
    today = timezone.localdate()
    if company.status != Company.Status.ACTIVE or not (company.contract_starts_on <= today <= company.contract_ends_on):
        raise ConflictError(code="company_not_operational", message="公司未启用或合同不在有效期内。")
    store = Store.objects.select_for_update().filter(id=home_store_id).first()
    if store is None:
        raise NotFoundError(details={"resource": "store", "id": home_store_id})
    if store.company_id != company.id:
        raise ValidationError(details={"field": "home_store_id", "code": "store_company_mismatch"})
    if store.status != Store.Status.ACTIVE:
        raise ConflictError(code="home_store_disabled", message="学员主门店必须处于正常状态。")
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and store.id != actor.primary_store_id:
        raise PermissionDenied()
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        if actor.primary_store_id is not None and store.id != actor.primary_store_id:
            raise PermissionDenied()
        if primary_trainer_id not in (None, actor.id):
            raise PermissionDenied()
        trainer = actor
    elif primary_trainer_id is None:
        trainer = None
    else:
        trainer = UserAccount.objects.select_for_update().filter(id=primary_trainer_id).first()
        if trainer is None:
            raise NotFoundError(details={"resource": "trainer", "id": primary_trainer_id})
        if (
            trainer.platform_role != UserAccount.PlatformRole.TRAINER
            or trainer.company_id != company.id
            or trainer.status != UserAccount.Status.ACTIVE
        ):
            raise ValidationError(details={"field": "primary_trainer_id", "code": "invalid_trainer"})
    if membership_starts_on > membership_expires_on:
        raise ValidationError(details={"field": "membership_period", "code": "invalid_order"})
    if membership_kind in [
        MembershipEntitlement.Kind.MONTH,
        MembershipEntitlement.Kind.QUARTER,
        MembershipEntitlement.Kind.YEAR,
    ] and membership_balance != 0:
        raise ValidationError(details={"field": "membership_balance", "code": "period_membership_zero"})

    account = UserAccount(
        mobile=mobile.strip(), name=name.strip(), platform_role=UserAccount.PlatformRole.STUDENT,
        company=company, primary_store=store, status=UserAccount.Status.ACTIVE,
    )
    try:
        validate_password(password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(details={"fields": {"password": [
            {"code": "invalid_password", "message": message} for message in exc.messages
        ]}}) from None
    account.set_password(password)
    try:
        account.full_clean(validate_unique=False)
        account.save()
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"accounts_useraccount_mobile_key"},
            sqlite_messages={"UNIQUE constraint failed: accounts_useraccount.mobile"},
        ):
            raise
        raise ConflictError(code="account_mobile_conflict", message="手机号已被使用。") from None

    profile = StudentProfile(
        company=company, account=account, home_store=store, primary_trainer=trainer,
        gender=gender, birth_date=birth_date, emergency_contact=emergency_contact.strip(),
        health_notes=health_notes.strip(), injury_history=injury_history.strip(),
        contraindications=contraindications.strip(), training_goal=training_goal.strip(),
        preferred_style=preferred_style.strip(), status=StudentProfile.Status.ACTIVE,
    )
    entitlement = MembershipEntitlement(
        company=company, student=profile, kind=membership_kind,
        starts_on=membership_starts_on, expires_on=membership_expires_on,
        balance=membership_balance,
    )
    try:
        profile.full_clean()
        profile.save()
        entitlement.student = profile
        entitlement.full_clean()
        entitlement.save()
        _record_entitlement_change(
            entitlement=entitlement,
            actor=actor,
            kind=MembershipEntitlementChange.Kind.CREATE,
            before_snapshot=None,
            reason="创建学员时建立初始会员权益。",
        )
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    return profile


_HEALTH_FIELDS = {
    "health_notes", "injury_history", "contraindications", "training_goal", "preferred_style",
}
_STUDENT_FIELDS = {"gender", "birth_date", "emergency_contact", "training_goal", "preferred_style"}
_PROFILE_FIELDS = _STUDENT_FIELDS | {
    "home_store_id", "primary_trainer_id", "gender", "birth_date", "status",
}
_MEMBERSHIP_FIELDS = {
    "membership_kind", "membership_starts_on", "membership_expires_on", "membership_balance",
}
_MEMBERSHIP_META_FIELDS = {"membership_change_type", "membership_change_reason"}


@transaction.atomic
def update_student(*, actor_account_id: int, student_id: int, values: dict) -> StudentProfile:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    student = StudentProfile.objects.select_for_update(of=("self",)).select_related(
        "home_store", "primary_trainer", "account",
    ).filter(id=student_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE or student is None:
        raise PermissionDenied()
    role = actor.platform_role
    if role == UserAccount.PlatformRole.SUPER_ADMIN:
        allowed = _PROFILE_FIELDS | _MEMBERSHIP_FIELDS | _MEMBERSHIP_META_FIELDS
    elif role == UserAccount.PlatformRole.COMPANY_ADMIN and actor.company_id == student.company_id:
        allowed = _PROFILE_FIELDS | _MEMBERSHIP_FIELDS | _MEMBERSHIP_META_FIELDS
    elif role == UserAccount.PlatformRole.STORE_MANAGER and actor.primary_store_id == student.home_store_id:
        allowed = (_PROFILE_FIELDS - {"home_store_id"}) | _MEMBERSHIP_FIELDS | _MEMBERSHIP_META_FIELDS
    elif role == UserAccount.PlatformRole.TRAINER and actor.id == student.primary_trainer_id:
        allowed = _HEALTH_FIELDS
    elif role == UserAccount.PlatformRole.STUDENT and actor.id == student.account_id:
        allowed = _STUDENT_FIELDS
    else:
        raise PermissionDenied()
    if not set(values).issubset(allowed):
        raise PermissionDenied()

    if "home_store_id" in values:
        store = Store.objects.select_for_update().filter(id=values.pop("home_store_id")).first()
        if store is None:
            raise NotFoundError(details={"resource": "store"})
        if store.company_id != student.company_id:
            raise ValidationError(details={"field": "home_store_id", "code": "store_company_mismatch"})
        if role == UserAccount.PlatformRole.STORE_MANAGER and store.id != actor.primary_store_id:
            raise PermissionDenied()
        # The joined account is read-optimized but deliberately not covered by
        # the profile row lock. Lock it explicitly before changing its store.
        student.account = UserAccount.objects.select_for_update().get(id=student.account_id)
        student.home_store = store
        student.account.primary_store = store
        student.account.save(update_fields=["primary_store", "updated_at"])
    if "primary_trainer_id" in values:
        trainer_id = values.pop("primary_trainer_id")
        if trainer_id != student.primary_trainer_id and TrainingPlan.objects.select_for_update().filter(
            model_version=TrainingPlan.ModelVersion.V2,
            student=student,
            status=TrainingPlan.Status.ACTIVE,
        ).exists():
            raise ConflictError(
                code="student_has_active_training_plan",
                message="必须先完成或暂停进行中的训练规划，才能更换主要训练师。",
            )
        trainer = None if trainer_id is None else UserAccount.objects.select_for_update().filter(id=trainer_id).first()
        if trainer is not None and (
            trainer.platform_role != UserAccount.PlatformRole.TRAINER
            or trainer.company_id != student.company_id
            or trainer.status != UserAccount.Status.ACTIVE
        ):
            raise ValidationError(details={"field": "primary_trainer_id", "code": "invalid_trainer"})
        student.primary_trainer = trainer

    # Reverse one-to-one relations are LEFT JOINed by select_related(), and
    # PostgreSQL rejects FOR UPDATE on a nullable join side. Lock the required
    # entitlement row explicitly instead.
    entitlement = MembershipEntitlement.objects.select_for_update().get(student=student)
    membership_change_type = values.pop("membership_change_type", None)
    membership_change_reason = values.pop("membership_change_reason", None)
    membership_values_present = bool(_MEMBERSHIP_FIELDS & set(values))
    if membership_values_present:
        if membership_change_type is None or not membership_change_reason or not membership_change_reason.strip():
            raise ValidationError(details={"field": "membership_change_reason", "code": "required"})
        allowed_change_fields = {
            MembershipEntitlementChange.Kind.RENEW: {"membership_starts_on", "membership_expires_on"},
            MembershipEntitlementChange.Kind.REPLACE: _MEMBERSHIP_FIELDS,
            MembershipEntitlementChange.Kind.BALANCE_CORRECTION: {"membership_balance"},
        }
        if membership_change_type not in allowed_change_fields or not (_MEMBERSHIP_FIELDS & set(values)).issubset(allowed_change_fields[membership_change_type]):
            raise ValidationError(details={"field": "membership_change_type", "code": "fields_mismatch"})
    elif membership_change_type is not None or membership_change_reason is not None:
        raise ValidationError(details={"field": "membership_change_type", "code": "no_membership_change"})
    before_snapshot = _entitlement_snapshot(entitlement) if membership_values_present else None
    membership_map = {
        "membership_kind": "kind", "membership_starts_on": "starts_on",
        "membership_expires_on": "expires_on", "membership_balance": "balance",
    }
    for source, target in membership_map.items():
        if source in values:
            setattr(entitlement, target, values.pop(source))
    if membership_values_present:
        future_bookings = student.bookings.select_for_update().filter(
            status="booked", schedule__starts_at__gt=timezone.now(),
        ).select_related("schedule")
        if entitlement.kind != before_snapshot["kind"] and future_bookings.exists():
            raise ConflictError(code="membership_kind_has_future_bookings", message="存在未来预约时不能更换会员卡类型。")
        for booking in future_bookings:
            schedule_date = timezone.localtime(booking.schedule.starts_at).date()
            if not (entitlement.starts_on <= schedule_date <= entitlement.expires_on):
                raise ConflictError(code="membership_period_excludes_booking", message="会员有效期不能排除已有未来预约。")
        held_total = student.bookings.filter(status="booked", hold_status="held").aggregate(total=models.Sum("hold_value"))["total"] or 0
        if entitlement.kind in [MembershipEntitlement.Kind.COUNT, MembershipEntitlement.Kind.STORED_VALUE] and entitlement.balance < held_total:
            raise ConflictError(code="membership_balance_below_holds", message="余额不能低于已有预约预占总额。")
    for field, value in values.items():
        setattr(student, field, value)
    if "status" in values and values["status"] == StudentProfile.Status.DISABLED:
        if TrainingPlan.objects.select_for_update().filter(
            model_version=TrainingPlan.ModelVersion.V2,
            student=student,
            status=TrainingPlan.Status.ACTIVE,
        ).exists():
            raise ConflictError(code="student_has_active_training_plan", message="学员存在进行中的训练规划。")
        if student.bookings.select_for_update().filter(
            status="booked", schedule__status__in=["draft", "published"],
        ).exists():
            raise ConflictError(code="student_has_unfulfilled_booking", message="学员存在未履约预约。")
        if student.attendance_records.select_for_update().filter(
            status__in=["present", "late"],
        ).exclude(class_record__status=ClassRecord.Status.COMPLETED).exists():
            raise ConflictError(code="student_has_unclosed_class_record", message="学员存在尚未完成的已履约课时档案。")
    try:
        student.full_clean()
        entitlement.full_clean()
        student.save()
        entitlement.save()
        if membership_values_present:
            _record_entitlement_change(
                entitlement=entitlement,
                actor=actor,
                kind=membership_change_type,
                before_snapshot=before_snapshot,
                reason=membership_change_reason,
            )
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    return student
