from __future__ import annotations

from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import UserAccount
from apps.people.models import StudentProfile
from apps.training.models import ClassRecord, TrainingPlan
from apps.venues.models import Company


def _one(queryset, *, resource: str, object_id):
    item = queryset.first()
    if item is None:
        raise NotFoundError(details={"resource": resource, "id": object_id})
    return item


def _actor(account_id: int, *, lock: bool = False) -> UserAccount:
    queryset = UserAccount.objects.select_for_update() if lock else UserAccount.objects
    actor = _one(queryset.filter(id=account_id), resource="account", object_id=account_id)
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _plan_scope(plan_id: int) -> dict:
    scope = TrainingPlan.objects.filter(
        id=plan_id, model_version=TrainingPlan.ModelVersion.V2,
    ).values("company_id", "student_id").first()
    if scope is None:
        raise NotFoundError(details={"resource": "training_plan", "id": plan_id})
    return scope


def _lock_plan_context(*, actor_account_id: int, plan_id: int):
    scope = _plan_scope(plan_id)
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    student = StudentProfile.objects.select_for_update(of=("self",)).select_related("primary_trainer").get(id=scope["student_id"])
    plan = TrainingPlan.objects.select_for_update(of=("self",)).select_related("company", "student", "trainer").get(id=plan_id)
    return actor, company, student, plan


def _clean_tags(value) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValidationError(details={"field": "focus_tags", "code": "invalid_string_list"})
    cleaned = [item.strip() for item in value]
    if any(not item for item in cleaned) or len(cleaned) != len(set(cleaned)):
        raise ValidationError(details={"field": "focus_tags", "code": "invalid_string_list"})
    return cleaned


def _assert_company_operational(company: Company) -> None:
    today = timezone.localdate()
    if company.status != Company.Status.ACTIVE or not (company.contract_starts_on <= today <= company.contract_ends_on):
        raise ConflictError(code="company_contract_inactive", message="公司当前不可新增或恢复训练规划。")


def _assert_plan_writer(*, actor: UserAccount, plan: TrainingPlan) -> None:
    if (
        actor.platform_role != UserAccount.PlatformRole.TRAINER
        or actor.id != plan.trainer_id
        or plan.student.primary_trainer_id != actor.id
    ):
        raise PermissionDenied()


def _model_error(exc: DjangoValidationError) -> ValidationError:
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in messages]
        for field, messages in exc.message_dict.items()
    }})


def _active_plan_unique_conflict(error: IntegrityError) -> bool:
    cause = error.__cause__
    if getattr(cause, "sqlstate", None) is not None:
        diagnostics = getattr(cause, "diag", None)
        return (
            getattr(cause, "sqlstate", None) == "23505"
            and getattr(diagnostics, "constraint_name", None) == "training_plan_one_active_student"
        )
    return str(cause or error) == "UNIQUE constraint failed: training_plans.student_id"


def _apply_values(plan: TrainingPlan, values: dict) -> None:
    allowed = {
        "title", "start_date", "end_date", "target_frequency_per_week",
        "goal_description", "focus_tags",
    }
    unknown = set(values) - allowed
    if unknown:
        raise ValidationError(details={"fields": {
            field: [{"code": "unknown_field", "message": "未知字段。"}]
            for field in sorted(unknown)
        }})
    for field, value in values.items():
        if field in {"title", "goal_description"}:
            value = value.strip()
        elif field == "focus_tags":
            value = _clean_tags(value)
        setattr(plan, field, value)


@transaction.atomic
def create_training_plan(
    *, actor_account_id: int, student_id: int, title: str,
    start_date: date, end_date: date, target_frequency_per_week: int,
    goal_description: str, focus_tags: list[str],
) -> TrainingPlan:
    scope = StudentProfile.objects.filter(id=student_id).values("company_id").first()
    if scope is None:
        raise NotFoundError(details={"resource": "student", "id": student_id})
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    student = _one(
        StudentProfile.objects.select_for_update(of=("self",)).select_related("company", "primary_trainer", "account").filter(id=student_id),
        resource="student", object_id=student_id,
    )
    if actor.platform_role != UserAccount.PlatformRole.TRAINER or student.primary_trainer_id != actor.id:
        raise PermissionDenied()
    if student.status != StudentProfile.Status.ACTIVE or student.account.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="student_disabled", message="停用学员不能创建训练规划。")
    if student.company_id != company.id:
        raise ConflictError(code="student_scope_changed", message="学员公司归属已变化。")
    _assert_company_operational(company)
    # Lock the current active row before relying on its absence. The partial
    # unique constraint remains the final PostgreSQL concurrency backstop.
    active = TrainingPlan.objects.select_for_update().filter(
        model_version=TrainingPlan.ModelVersion.V2,
        student=student,
        status=TrainingPlan.Status.ACTIVE,
    ).first()
    if active is not None:
        raise ConflictError(code="active_training_plan_exists", message="学员已有进行中的训练规划。")
    plan = TrainingPlan(
        model_version=TrainingPlan.ModelVersion.V2,
        company=company,
        student=student,
        trainer=actor,
        status=TrainingPlan.Status.ACTIVE,
    )
    _apply_values(plan, {
        "title": title,
        "start_date": start_date,
        "end_date": end_date,
        "target_frequency_per_week": target_frequency_per_week,
        "goal_description": goal_description,
        "focus_tags": focus_tags,
    })
    try:
        plan.full_clean(validate_unique=False, validate_constraints=False)
        plan.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    except IntegrityError as exc:
        if _active_plan_unique_conflict(exc):
            raise ConflictError(code="active_training_plan_exists", message="学员已有进行中的训练规划。") from None
        raise
    return plan


@transaction.atomic
def update_training_plan(*, actor_account_id: int, plan_id: int, values: dict) -> TrainingPlan:
    actor, _, _, plan = _lock_plan_context(actor_account_id=actor_account_id, plan_id=plan_id)
    _assert_plan_writer(actor=actor, plan=plan)
    if plan.status == TrainingPlan.Status.COMPLETED:
        raise ConflictError(code="training_plan_completed", message="已完成规划不可修改。")
    _apply_values(plan, values)
    if plan.class_records.exclude(
        class_date__gte=plan.start_date,
        class_date__lte=plan.end_date,
    ).exists():
        raise ConflictError(
            code="training_plan_period_excludes_records",
            message="规划日期范围不能排除已关联课时档案。",
        )
    try:
        plan.full_clean(validate_unique=False, validate_constraints=False)
        plan.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    return plan


@transaction.atomic
def pause_training_plan(*, actor_account_id: int, plan_id: int) -> TrainingPlan:
    actor, _, _, plan = _lock_plan_context(actor_account_id=actor_account_id, plan_id=plan_id)
    _assert_plan_writer(actor=actor, plan=plan)
    if plan.status == TrainingPlan.Status.PAUSED:
        return plan
    if plan.status != TrainingPlan.Status.ACTIVE:
        raise ConflictError(code="training_plan_not_pausable", message="只有进行中规划可以暂停。")
    plan.status = TrainingPlan.Status.PAUSED
    plan.save(update_fields=["status", "updated_at"])
    return plan


@transaction.atomic
def resume_training_plan(*, actor_account_id: int, plan_id: int) -> TrainingPlan:
    actor, company, _, plan = _lock_plan_context(actor_account_id=actor_account_id, plan_id=plan_id)
    _assert_plan_writer(actor=actor, plan=plan)
    if plan.status == TrainingPlan.Status.ACTIVE:
        return plan
    if plan.status != TrainingPlan.Status.PAUSED:
        raise ConflictError(code="training_plan_not_resumable", message="只有已暂停规划可以恢复。")
    _assert_company_operational(company)
    if TrainingPlan.objects.select_for_update().filter(
        model_version=TrainingPlan.ModelVersion.V2,
        student_id=plan.student_id,
        status=TrainingPlan.Status.ACTIVE,
    ).exclude(id=plan.id).exists():
        raise ConflictError(code="active_training_plan_exists", message="学员已有进行中的训练规划。")
    plan.status = TrainingPlan.Status.ACTIVE
    try:
        plan.save(update_fields=["status", "updated_at"])
    except IntegrityError as exc:
        if _active_plan_unique_conflict(exc):
            raise ConflictError(code="active_training_plan_exists", message="学员已有进行中的训练规划。") from None
        raise
    return plan


@transaction.atomic
def complete_training_plan(*, actor_account_id: int, plan_id: int) -> TrainingPlan:
    actor, _, _, plan = _lock_plan_context(actor_account_id=actor_account_id, plan_id=plan_id)
    _assert_plan_writer(actor=actor, plan=plan)
    if plan.status == TrainingPlan.Status.COMPLETED:
        return plan
    if plan.status not in [TrainingPlan.Status.ACTIVE, TrainingPlan.Status.PAUSED]:
        raise ConflictError(code="training_plan_not_completable", message="规划当前不能完成。")
    plan.status = TrainingPlan.Status.COMPLETED
    plan.save(update_fields=["status", "updated_at"])
    return plan


@transaction.atomic
def delete_training_plan(*, actor_account_id: int, plan_id: int) -> None:
    actor, _, _, plan = _lock_plan_context(actor_account_id=actor_account_id, plan_id=plan_id)
    _assert_plan_writer(actor=actor, plan=plan)
    if plan.status == TrainingPlan.Status.COMPLETED:
        raise ConflictError(code="training_plan_completed", message="已完成规划必须保留。")
    if ClassRecord.objects.select_for_update().filter(plan=plan).exists():
        raise ConflictError(code="training_plan_has_records", message="已有课时档案的规划必须保留。")
    plan.delete()
