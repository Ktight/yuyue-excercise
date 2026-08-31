from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, connection, models, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.media_references import parse_reference
from apps.accounts.models import UserAccount
from apps.feedback.models import StageReport, StudentFeedback
from apps.people.models import BodyAssessment, StudentProfile
from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord, MediaReference, MediaStorageOperation
from apps.venues.models import Company


SNAPSHOT_KEYS = {
    "schema_version", "generated_at", "period", "total_sessions", "attendance",
    "rating_trend", "assessment_comparison", "feedback_distribution",
    "trainer_comment_summary", "student_feedback_summary",
}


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


def _model_error(exc: DjangoValidationError) -> ValidationError:
    messages = exc.message_dict if hasattr(exc, "message_dict") else {"__all__": exc.messages}
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in values]
        for field, values in messages.items()
    }})


def _company_operational(company: Company) -> None:
    today = timezone.localdate()
    if company.status != Company.Status.ACTIVE or not (
        company.contract_starts_on <= today <= company.contract_ends_on
    ):
        raise ConflictError(code="company_contract_inactive", message="公司当前不可新增或修改训练结果。")


def _student_operational(student: StudentProfile) -> None:
    if student.status != StudentProfile.Status.ACTIVE or student.account.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="student_disabled", message="停用学员不能新增或修改训练结果。")


def _feedback_unique_conflict(error: IntegrityError) -> bool:
    cause = error.__cause__
    if connection.vendor == "postgresql":
        name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        return (
            getattr(cause, "sqlstate", None) == "23505"
            and bool(name and name.startswith("student_feedbacks_class_record_id_") and name.endswith("_uniq"))
        )
    if connection.vendor == "sqlite":
        return str(cause or error) == "UNIQUE constraint failed: student_feedbacks.class_record_id"
    return False


def _clean_text(value, *, field: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(details={"field": field, "code": "invalid_string"})
    return value.strip()


def _feedback_media_rows(
    *, actor: UserAccount, company_id: int, feedback_id: int | None, references: list[str],
) -> tuple[list[MediaReference], list[MediaReference]]:
    if not isinstance(references, list) or len(references) > 9 or len(references) != len(set(references)):
        raise ValidationError(details={"field": "photos", "code": "invalid_count_or_duplicate"})
    if any(not isinstance(value, str) or "://" in value for value in references):
        raise ValidationError(details={"field": "photos", "code": "external_url_not_allowed"})
    desired_ids = [parse_reference(value) for value in references]
    current_ids = list(MediaReference.objects.filter(
        company_id=company_id,
        purpose=MediaReference.Purpose.STUDENT_FEEDBACK,
        object_id=feedback_id,
        state=MediaReference.State.AVAILABLE,
    ).values_list("id", flat=True)) if feedback_id is not None else []
    locked = list(MediaReference.objects.select_for_update().filter(
        id__in=set(desired_ids) | set(current_ids),
    ).order_by("id"))
    by_id = {item.id: item for item in locked}
    if any(item_id not in by_id for item_id in desired_ids):
        raise ValidationError(details={"field": "photos", "code": "not_found"})
    desired = [by_id[item_id] for item_id in desired_ids]
    for item in desired:
        if (
            item.purpose != MediaReference.Purpose.STUDENT_FEEDBACK
            or item.company_id != company_id
            or item.state != MediaReference.State.AVAILABLE
            or item.object_id not in {None, feedback_id}
            or (item.object_id is None and item.uploaded_by_id != actor.id)
        ):
            raise PermissionDenied()
    removed = [
        by_id[item_id] for item_id in current_ids
        if item_id not in set(desired_ids) and item_id in by_id
    ]
    return desired, removed


def _apply_feedback_media(
    *, feedback_id: int, desired: list[MediaReference], removed: list[MediaReference],
) -> list[str]:
    for item in removed:
        item.state = MediaReference.State.PENDING_DELETE
        item.save(update_fields=["state", "updated_at"])
        for storage_key in (item.storage_key, item.thumbnail_storage_key):
            MediaStorageOperation.objects.get_or_create(
                operation_type=MediaStorageOperation.OperationType.DELETE,
                storage_key=storage_key,
                defaults={
                    "media_reference": item,
                    "state": MediaStorageOperation.State.PENDING,
                },
            )
    for index, item in enumerate(desired):
        item.object_id = feedback_id
        item.sort_order = index
        item.save(update_fields=["object_id", "sort_order", "updated_at"])
    return [item.reference for item in desired]


def _feedback_scope(record_id: int):
    scope = ClassRecord.objects.filter(id=record_id).values(
        "company_id", "schedule_id", "student_id", "attendance_id",
    ).first()
    if scope is None:
        raise NotFoundError(details={"resource": "class_record", "id": record_id})
    return scope


@transaction.atomic
def create_student_feedback(
    *, actor_account_id: int, class_record_id: int, feeling: str,
    improvement_note: str = "", comment: str = "", photos: list[str] | None = None,
) -> StudentFeedback:
    scope = _feedback_scope(class_record_id)
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    schedule = CourseSchedule.objects.select_for_update().get(id=scope["schedule_id"])
    student = StudentProfile.objects.select_for_update().select_related("account").get(id=scope["student_id"])
    Attendance.objects.select_for_update().get(id=scope["attendance_id"])
    record = ClassRecord.objects.select_for_update().get(id=class_record_id)
    if actor.platform_role != UserAccount.PlatformRole.STUDENT or student.account_id != actor.id:
        raise PermissionDenied()
    if record.schedule_id != schedule.id or record.student_id != student.id or record.company_id != company.id:
        raise ConflictError(code="class_record_scope_changed", message="课时档案归属已变化，请重试。")
    _company_operational(company)
    _student_operational(student)
    if record.status != ClassRecord.Status.COMPLETED:
        raise ConflictError(code="class_record_not_completed", message="只能对已完成课时档案提交反馈。")
    if StudentFeedback.objects.filter(class_record=record).exists():
        raise ConflictError(code="student_feedback_exists", message="该课时档案已有反馈。")
    desired, removed = _feedback_media_rows(
        actor=actor, company_id=company.id, feedback_id=None, references=photos or [],
    )
    feedback = StudentFeedback(
        company=company, class_record=record, student=student, feeling=feeling,
        improvement_note=_clean_text(improvement_note, field="improvement_note"),
        comment=_clean_text(comment, field="comment"), photos=[],
    )
    try:
        feedback.full_clean(validate_unique=False, validate_constraints=False)
        feedback.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    except IntegrityError as exc:
        if _feedback_unique_conflict(exc):
            raise ConflictError(code="student_feedback_exists", message="该课时档案已有反馈。") from None
        raise
    feedback.photos = _apply_feedback_media(
        feedback_id=feedback.id, desired=desired, removed=removed,
    )
    if feedback.photos:
        feedback.save(update_fields=["photos", "updated_at"])
    return feedback


@transaction.atomic
def update_student_feedback(
    *, actor_account_id: int, feedback_id: int, values: dict,
) -> StudentFeedback:
    values = dict(values)
    unknown = set(values) - {"feeling", "improvement_note", "comment", "photos"}
    if unknown or not values:
        raise ValidationError(details={"field": "request", "code": "unknown_or_empty"})
    scope = StudentFeedback.objects.filter(id=feedback_id).values(
        "company_id", "student_id", "class_record_id",
        "class_record__schedule_id", "class_record__attendance_id",
    ).first()
    if scope is None:
        raise NotFoundError(details={"resource": "student_feedback", "id": feedback_id})
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    CourseSchedule.objects.select_for_update().get(id=scope["class_record__schedule_id"])
    student = StudentProfile.objects.select_for_update().select_related("account").get(id=scope["student_id"])
    Attendance.objects.select_for_update().get(id=scope["class_record__attendance_id"])
    ClassRecord.objects.select_for_update().get(id=scope["class_record_id"])
    if actor.platform_role != UserAccount.PlatformRole.STUDENT or student.account_id != actor.id:
        raise PermissionDenied()
    _company_operational(company)
    _student_operational(student)
    requested_photos = values.pop("photos", None)
    desired = removed = None
    if requested_photos is not None:
        desired, removed = _feedback_media_rows(
            actor=actor, company_id=company.id, feedback_id=feedback_id, references=requested_photos,
        )
        photo_values = _apply_feedback_media(
            feedback_id=feedback_id, desired=desired, removed=removed,
        )
    feedback = StudentFeedback.objects.select_for_update().get(id=feedback_id)
    for field, value in values.items():
        setattr(feedback, field, value if field == "feeling" else _clean_text(value, field=field))
    if requested_photos is not None:
        feedback.photos = photo_values
    try:
        feedback.full_clean(validate_unique=False, validate_constraints=False)
        feedback.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    return feedback


def _day_bounds(start_date: date, end_date: date):
    zone = timezone.get_current_timezone()
    return (
        timezone.make_aware(datetime.combine(start_date, time.min), zone),
        timezone.make_aware(datetime.combine(end_date + timedelta(days=1), time.min), zone),
    )


def _assessment_snapshot(item: BodyAssessment | None):
    if item is None:
        return None
    return {
        "id": str(item.id),
        "assess_date": item.assess_date.isoformat(),
        "height": item.height,
        "weight": item.weight,
        "posture_spine": item.posture_spine,
        "posture_pelvis": item.posture_pelvis,
        "posture_shoulder": item.posture_shoulder,
        "flexibility_score": item.flexibility_score,
        "core_strength_score": item.core_strength_score,
        "photos": list(item.photos),
        "notes": item.notes,
    }


def generate_report_snapshot(*, student_id: int, start_date: date, end_date: date, generated_at=None) -> dict:
    generated_at = generated_at or timezone.now()
    records = ClassRecord.objects.filter(
        student_id=student_id,
        status=ClassRecord.Status.COMPLETED,
        class_date__gte=start_date,
        class_date__lte=end_date,
    ).select_related("trainer").order_by("class_date", "id")
    record_rows = list(records)
    start_at, end_before = _day_bounds(start_date, end_date)
    attendance_rows = list(Attendance.objects.filter(
        student_id=student_id,
        schedule__status=CourseSchedule.Status.COMPLETED,
        schedule__starts_at__gte=start_at,
        schedule__starts_at__lt=end_before,
    ).values_list("status", flat=True))
    attendance_counts = Counter(attendance_rows)
    attendance_total = sum(attendance_counts.get(value, 0) for value in Attendance.Status.values)
    rate = None if attendance_total == 0 else (
        Decimal(attendance_counts[Attendance.Status.PRESENT] + attendance_counts[Attendance.Status.LATE])
        * Decimal(100) / Decimal(attendance_total)
    ).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    feedback_rows = list(StudentFeedback.objects.filter(
        student_id=student_id,
        class_record__status=ClassRecord.Status.COMPLETED,
        class_record__class_date__gte=start_date,
        class_record__class_date__lte=end_date,
    ).select_related("class_record").order_by("class_record__class_date", "id"))
    feedback_counts = Counter(item.feeling for item in feedback_rows)
    before = BodyAssessment.objects.filter(
        student_id=student_id, assess_date__lte=start_date,
    ).order_by("-assess_date", "-id").first()
    after = BodyAssessment.objects.filter(
        student_id=student_id, assess_date__lte=end_date,
    ).order_by("-assess_date", "-id").first()
    return {
        "schema_version": 1,
        "generated_at": generated_at.isoformat(),
        "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        "total_sessions": len(record_rows),
        "attendance": {
            **{value: attendance_counts.get(value, 0) for value in Attendance.Status.values},
            "total": attendance_total,
            "attendance_rate": None if rate is None else float(rate),
        },
        "rating_trend": [
            {"date": item.class_date.isoformat(), "rating": item.completion_rating}
            for item in record_rows if item.completion_rating is not None
        ],
        "assessment_comparison": {
            "before": _assessment_snapshot(before),
            "after": _assessment_snapshot(after),
        },
        "feedback_distribution": {
            **{value: feedback_counts.get(value, 0) for value in StudentFeedback.Feeling.values},
            "total": sum(feedback_counts.values()),
        },
        "trainer_comment_summary": [
            {
                "class_record_id": str(item.id),
                "date": item.class_date.isoformat(),
                "trainer_id": str(item.trainer_id),
                "trainer_name": item.trainer.name,
                "comment": item.trainer_notes,
            }
            for item in record_rows if item.trainer_notes.strip()
        ],
        "student_feedback_summary": [
            {
                "feedback_id": str(item.id),
                "class_record_id": str(item.class_record_id),
                "date": item.class_record.class_date.isoformat(),
                "feeling": item.feeling,
                "improvement_note": item.improvement_note,
                "comment": item.comment,
            }
            for item in feedback_rows
        ],
    }


def _validate_period(start_date: date, end_date: date) -> None:
    if start_date > end_date:
        raise ValidationError(details={"field": "end_date", "code": "date_order"})
    if end_date > timezone.localdate():
        raise ValidationError(details={"field": "end_date", "code": "future_date"})


def _report_scope(report_id: int):
    scope = StageReport.objects.filter(id=report_id).values("company_id", "student_id").first()
    if scope is None:
        raise NotFoundError(details={"resource": "stage_report", "id": report_id})
    return scope


def _lock_report_context(*, actor_account_id: int, student_id: int | None = None, report_id: int | None = None):
    if report_id is not None:
        scope = _report_scope(report_id)
        student_id = scope["student_id"]
        company_id = scope["company_id"]
    else:
        scope = StudentProfile.objects.filter(id=student_id).values("company_id").first()
        if scope is None:
            raise NotFoundError(details={"resource": "student", "id": student_id})
        company_id = scope["company_id"]
    company = Company.objects.select_for_update().get(id=company_id)
    actor = _actor(actor_account_id, lock=True)
    student = StudentProfile.objects.select_for_update().select_related("account").get(id=student_id)
    report = None
    if report_id is not None:
        report = StageReport.objects.select_for_update().select_related("student", "generated_by").get(id=report_id)
    return actor, company, student, report


def _assert_report_writer(*, actor: UserAccount, student: StudentProfile, report: StageReport | None = None):
    if (
        actor.platform_role != UserAccount.PlatformRole.TRAINER
        or student.primary_trainer_id != actor.id
        or actor.company_id != student.company_id
        or (report is not None and report.generated_by_id != actor.id)
    ):
        raise PermissionDenied()


@transaction.atomic
def preview_stage_report(
    *, actor_account_id: int, student_id: int, start_date: date, end_date: date,
) -> dict:
    actor, company, student, _ = _lock_report_context(
        actor_account_id=actor_account_id, student_id=student_id,
    )
    _assert_report_writer(actor=actor, student=student)
    _company_operational(company)
    _student_operational(student)
    _validate_period(start_date, end_date)
    return generate_report_snapshot(student_id=student.id, start_date=start_date, end_date=end_date)


@transaction.atomic
def create_stage_report(
    *, actor_account_id: int, student_id: int, start_date: date, end_date: date,
    trainer_comment: str = "", next_stage_advice: str = "",
) -> StageReport:
    actor, company, student, _ = _lock_report_context(
        actor_account_id=actor_account_id, student_id=student_id,
    )
    _assert_report_writer(actor=actor, student=student)
    _company_operational(company)
    _student_operational(student)
    _validate_period(start_date, end_date)
    version = (StageReport.objects.filter(student=student).aggregate(value=models.Max("version"))["value"] or 0) + 1
    report = StageReport(
        company=company, student=student, generated_by=actor, version=version,
        start_date=start_date, end_date=end_date,
        snapshot=generate_report_snapshot(student_id=student.id, start_date=start_date, end_date=end_date),
        trainer_comment=_clean_text(trainer_comment, field="trainer_comment"),
        next_stage_advice=_clean_text(next_stage_advice, field="next_stage_advice"),
    )
    try:
        report.full_clean()
        report.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    except IntegrityError as exc:
        cause = exc.__cause__
        name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        known = (
            connection.vendor == "postgresql"
            and getattr(cause, "sqlstate", None) == "23505"
            and name == "stage_report_student_version_uniq"
        ) or (
            connection.vendor == "sqlite"
            and str(cause or exc) == "UNIQUE constraint failed: stage_reports.student_id, stage_reports.version"
        )
        if known:
            raise ConflictError(code="stage_report_version_conflict", message="报告版本发生并发冲突，请重试。") from None
        raise
    return report


@transaction.atomic
def update_stage_report(*, actor_account_id: int, report_id: int, values: dict) -> StageReport:
    values = dict(values)
    unknown = set(values) - {"start_date", "end_date", "trainer_comment", "next_stage_advice"}
    if unknown or not values:
        raise ValidationError(details={"field": "request", "code": "unknown_or_empty"})
    actor, company, student, report = _lock_report_context(
        actor_account_id=actor_account_id, report_id=report_id,
    )
    _assert_report_writer(actor=actor, student=student, report=report)
    _company_operational(company)
    _student_operational(student)
    if report.status != StageReport.Status.DRAFT:
        raise ConflictError(code="stage_report_published", message="已发布报告不可修改。")
    for field, value in values.items():
        setattr(report, field, _clean_text(value, field=field) if field in {"trainer_comment", "next_stage_advice"} else value)
    _validate_period(report.start_date, report.end_date)
    if "start_date" in values or "end_date" in values:
        report.snapshot = generate_report_snapshot(
            student_id=student.id, start_date=report.start_date, end_date=report.end_date,
        )
    try:
        report.full_clean()
        report.save()
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    return report


@transaction.atomic
def refresh_stage_report(*, actor_account_id: int, report_id: int) -> StageReport:
    actor, company, student, report = _lock_report_context(
        actor_account_id=actor_account_id, report_id=report_id,
    )
    _assert_report_writer(actor=actor, student=student, report=report)
    _company_operational(company)
    _student_operational(student)
    if report.status != StageReport.Status.DRAFT:
        raise ConflictError(code="stage_report_published", message="已发布报告不可刷新。")
    report.snapshot = generate_report_snapshot(
        student_id=student.id, start_date=report.start_date, end_date=report.end_date,
    )
    report.save(update_fields=["snapshot", "updated_at"])
    return report


@transaction.atomic
def publish_stage_report(*, actor_account_id: int, report_id: int) -> StageReport:
    actor, company, student, report = _lock_report_context(
        actor_account_id=actor_account_id, report_id=report_id,
    )
    _assert_report_writer(actor=actor, student=student, report=report)
    _company_operational(company)
    _student_operational(student)
    if report.status == StageReport.Status.PUBLISHED:
        return report
    report.snapshot = generate_report_snapshot(
        student_id=student.id, start_date=report.start_date, end_date=report.end_date,
    )
    report.status = StageReport.Status.PUBLISHED
    report.published_at = timezone.now()
    try:
        report.full_clean()
        report.save(update_fields=["snapshot", "status", "published_at", "updated_at"])
    except DjangoValidationError as exc:
        raise _model_error(exc) from None
    return report
