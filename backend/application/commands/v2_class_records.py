from copy import deepcopy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, models, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import UserAccount
from apps.people.models import StudentProfile
from apps.scheduling.models import Attendance, CourseSchedule, CourseTemplate
from apps.training.models import ClassRecord, ClassTemplate, TrainingPlan
from apps.venues.models import Company


POSE_GROUPS = ("warmup", "main", "cooldown")
POSE_FIELDS = {"name", "duration", "notes", "variations", "assists"}
_UNSET = object()
RECORD_WRITE_FIELDS = {
    "source_template_id", "plan_id", "theme", "pose_sequence", "trainer_notes", "homework",
    "completion_rating", "improvement_tags", "next_focus", "status",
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


def validate_pose_sequence(value) -> dict:
    if value in (None, {}):
        return {group: [] for group in POSE_GROUPS}
    if not isinstance(value, dict) or set(value) != set(POSE_GROUPS):
        raise ValidationError(details={"field": "pose_sequence", "code": "invalid_shape"})
    cleaned = {}
    for group in POSE_GROUPS:
        entries = value[group]
        if not isinstance(entries, list):
            raise ValidationError(details={"field": f"pose_sequence.{group}", "code": "invalid_type"})
        cleaned[group] = []
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict) or set(entry) != POSE_FIELDS:
                raise ValidationError(details={"field": f"pose_sequence.{group}.{index}", "code": "invalid_shape"})
            name = entry["name"].strip() if isinstance(entry["name"], str) else ""
            duration = entry["duration"]
            if not name or isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration <= 0:
                raise ValidationError(details={"field": f"pose_sequence.{group}.{index}", "code": "invalid_pose"})
            if any(not isinstance(entry[field], str) for field in POSE_FIELDS - {"name", "duration"}):
                raise ValidationError(details={"field": f"pose_sequence.{group}.{index}", "code": "invalid_pose"})
            cleaned[group].append({
                "name": name,
                "duration": duration,
                "notes": entry["notes"].strip(),
                "variations": entry["variations"].strip(),
                "assists": entry["assists"].strip(),
            })
    return cleaned


def _string_list(value, *, field: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValidationError(details={"field": field, "code": "invalid_string_list"})
    cleaned = [item.strip() for item in value]
    if any(not item for item in cleaned) or len(cleaned) != len(set(cleaned)):
        raise ValidationError(details={"field": field, "code": "invalid_string_list"})
    return cleaned


def _django_validation(exc: DjangoValidationError) -> ValidationError:
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in messages]
        for field, messages in exc.message_dict.items()
    }})


def _class_record_unique_conflict(error: IntegrityError) -> str | None:
    cause = error.__cause__
    if getattr(cause, "sqlstate", None) is not None:
        if getattr(cause, "sqlstate", None) != "23505":
            return None
        name = getattr(getattr(cause, "diag", None), "constraint_name", None)
        if (
            name == "class_records_attendance_id_key"
            or bool(name and name.startswith("class_records_attendance_id_") and name.endswith("_uniq"))
        ):
            return "class_record_already_exists"
        if name == "class_record_plan_session_uniq":
            return "training_plan_session_conflict"
        return None
    message = str(cause or error)
    if message == "UNIQUE constraint failed: class_records.attendance_id":
        return "class_record_already_exists"
    if message == "UNIQUE constraint failed: class_records.plan_id, class_records.session_number":
        return "training_plan_session_conflict"
    return None


def _assert_company_operational(company: Company) -> None:
    today = timezone.localdate()
    if company.status != Company.Status.ACTIVE or not (company.contract_starts_on <= today <= company.contract_ends_on):
        raise ConflictError(code="company_contract_inactive", message="公司当前不可新增课时档案。")


def _usable_template(*, actor: UserAccount, template_id: int | None, company_id: int) -> ClassTemplate | None:
    if template_id is None:
        return None
    template = _one(
        ClassTemplate.objects.select_for_update().filter(id=template_id),
        resource="class_template", object_id=template_id,
    )
    if template.company_id != company_id or template.status != ClassTemplate.Status.ACTIVE:
        raise ConflictError(code="class_template_unavailable", message="课时模板不可用。")
    if template.scope == ClassTemplate.Scope.PERSONAL and template.creator_id != actor.id:
        raise PermissionDenied()
    return template


def _record_values(*, data: dict, template: ClassTemplate | None) -> dict:
    unknown = set(data) - RECORD_WRITE_FIELDS
    if unknown:
        raise ValidationError(details={"fields": {
            field: [{"code": "unknown_field", "message": "未知字段。"}]
            for field in sorted(unknown)
        }})
    theme = str(data.get("theme", "")).strip()
    if not theme:
        raise ValidationError(details={"field": "theme", "code": "required"})
    pose_source = data.get("pose_sequence", template.pose_sequence if template else {})
    notes_source = data.get("trainer_notes", template.notes_template if template else "")
    rating = data.get("completion_rating")
    if rating is not None and (isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5):
        raise ValidationError(details={"field": "completion_rating", "code": "out_of_range"})
    status = data.get("status", ClassRecord.Status.DRAFT)
    if status not in ClassRecord.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    return {
        "theme": theme,
        "pose_sequence": deepcopy(validate_pose_sequence(pose_source)),
        "trainer_notes": str(notes_source).strip(),
        "homework": str(data.get("homework", "")).strip(),
        "completion_rating": rating,
        "improvement_tags": _string_list(data.get("improvement_tags", []), field="improvement_tags"),
        "next_focus": str(data.get("next_focus", "")).strip(),
        "status": status,
    }


def _requested_plan_id(data: dict):
    if "plan_id" not in data:
        return _UNSET
    value = data["plan_id"]
    if value is None:
        return None
    if type(value) is not int or value < 1:
        raise ValidationError(details={"field": "plan_id", "code": "invalid_integer"})
    return value


def _choose_plan(
    *, student_id: int, company_id: int, class_date, requested_plan_id,
    locked_plans: dict[int, TrainingPlan] | None = None,
) -> TrainingPlan | None:
    if requested_plan_id is None:
        return None
    if locked_plans is None:
        queryset = TrainingPlan.objects.select_for_update().filter(
            model_version=TrainingPlan.ModelVersion.V2,
        )
        if requested_plan_id is _UNSET:
            plan = queryset.filter(
                student_id=student_id,
                status=TrainingPlan.Status.ACTIVE,
                start_date__lte=class_date,
                end_date__gte=class_date,
            ).first()
        else:
            plan = queryset.filter(id=requested_plan_id).first()
    elif requested_plan_id is _UNSET:
        plan = next((
            item for item in locked_plans.values()
            if item.student_id == student_id
            and item.status == TrainingPlan.Status.ACTIVE
            and item.start_date <= class_date <= item.end_date
        ), None)
    else:
        plan = locked_plans.get(requested_plan_id)
    if requested_plan_id is not _UNSET and plan is None:
        raise NotFoundError(details={"resource": "training_plan", "id": requested_plan_id})
    if plan is None:
        return None
    if (
        plan.company_id != company_id
        or plan.student_id != student_id
        or not plan.start_date <= class_date <= plan.end_date
    ):
        raise ConflictError(code="training_plan_scope_invalid", message="训练规划与学员、公司或上课日期不匹配。")
    return plan


def _allocate_plan_session(plan: TrainingPlan | None) -> int | None:
    if plan is None:
        return None
    number = plan.next_session_number
    plan.next_session_number += 1
    plan.save(update_fields=["next_session_number", "updated_at"])
    return number


def _create_locked(
    *, actor: UserAccount, company: Company, schedule: CourseSchedule,
    student: StudentProfile, attendance: Attendance, data: dict,
    locked_plans: dict[int, TrainingPlan] | None = None,
) -> ClassRecord:
    if actor.platform_role != UserAccount.PlatformRole.TRAINER or actor.id != schedule.trainer_id:
        raise PermissionDenied()
    if (
        attendance.company_id != company.id
        or attendance.schedule_id != schedule.id
        or attendance.student_id != student.id
    ):
        raise ConflictError(code="attendance_scope_changed", message="签到归属已变化，请重试。")
    if student.status != StudentProfile.Status.ACTIVE:
        raise ConflictError(code="student_disabled", message="停用学员不能产生新训练数据。")
    if attendance.status not in [Attendance.Status.PRESENT, Attendance.Status.LATE]:
        raise ConflictError(code="attendance_not_eligible", message="只有出勤或迟到签到可以创建课时档案。")
    if ClassRecord.objects.filter(attendance_id=attendance.id).exists():
        raise ConflictError(code="class_record_already_exists", message="该签到已有课时档案。")
    if timezone.now() < schedule.starts_at:
        raise ConflictError(code="schedule_not_started", message="场次开始后才能创建课时档案。")
    _assert_company_operational(company)
    template = _usable_template(
        actor=actor, template_id=data.get("source_template_id"), company_id=company.id,
    )
    values = _record_values(data=data, template=template)
    class_date = timezone.localtime(schedule.starts_at).date()
    plan = _choose_plan(
        student_id=attendance.student_id,
        company_id=company.id,
        class_date=class_date,
        requested_plan_id=_requested_plan_id(data),
        locked_plans=locked_plans,
    )
    session_number = _allocate_plan_session(plan)
    record = ClassRecord(
        company=company, attendance=attendance, schedule=schedule,
        student_id=attendance.student_id, trainer=actor, store_id=schedule.store_id,
        plan=plan, session_number=session_number, source_template=template,
        class_date=class_date,
        **values,
    )
    try:
        record.full_clean()
        record.save()
    except DjangoValidationError as exc:
        raise _django_validation(exc) from None
    except IntegrityError as exc:
        code = _class_record_unique_conflict(exc)
        if code == "class_record_already_exists":
            raise ConflictError(code=code, message="该签到已有课时档案。") from None
        if code == "training_plan_session_conflict":
            raise ConflictError(code=code, message="规划课次序号发生并发冲突，请重试。") from None
        raise
    return record


@transaction.atomic
def create_class_record(*, actor_account_id: int, attendance_id: int, data: dict) -> ClassRecord:
    scope = Attendance.objects.filter(id=attendance_id).values(
        "company_id", "schedule_id", "student_id",
    ).first()
    if scope is None:
        raise NotFoundError(details={"resource": "attendance", "id": attendance_id})
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    schedule = CourseSchedule.objects.select_for_update().get(id=scope["schedule_id"])
    student = StudentProfile.objects.select_for_update().get(id=scope["student_id"])
    attendance = _one(
        Attendance.objects.select_for_update().filter(id=attendance_id),
        resource="attendance", object_id=attendance_id,
    )
    return _create_locked(
        actor=actor, company=company, schedule=schedule, student=student,
        attendance=attendance, data=data,
    )


@transaction.atomic
def batch_create_class_records(
    *, actor_account_id: int, schedule_id: int, common_data: dict,
    student_overrides: dict,
) -> list[ClassRecord]:
    scope = CourseSchedule.objects.filter(id=schedule_id).values("company_id").first()
    if scope is None:
        raise NotFoundError(details={"resource": "course_schedule", "id": schedule_id})
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule", object_id=schedule_id,
    )
    if actor.platform_role != UserAccount.PlatformRole.TRAINER or actor.id != schedule.trainer_id:
        raise PermissionDenied()
    student_ids = list(
        Attendance.objects.filter(
            schedule_id=schedule.id,
            status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        ).values_list("student_id", flat=True).order_by("student_id")
    )
    students = {
        item.id: item for item in StudentProfile.objects.select_for_update().filter(
            id__in=student_ids,
        ).order_by("id")
    }
    attendances = list(
        Attendance.objects.select_for_update().filter(
            schedule_id=schedule.id,
            status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        ).order_by("id")
    )
    if not attendances:
        raise ConflictError(code="no_eligible_attendance", message="该场次没有可建档的出勤或迟到学员。")
    if any(students[item.student_id].status != StudentProfile.Status.ACTIVE for item in attendances):
        raise ConflictError(code="student_disabled", message="停用学员不能产生新训练数据。")
    allowed_student_keys = {str(item.student_id) for item in attendances}
    if not isinstance(student_overrides, dict) or set(student_overrides) - allowed_student_keys:
        raise ValidationError(details={"field": "student_overrides", "code": "student_scope_invalid"})
    merged_by_attendance = {}
    explicit_plan_ids = set()
    auto_student_ids = set()
    class_date = timezone.localtime(schedule.starts_at).date()
    for attendance in attendances:
        override = student_overrides.get(str(attendance.student_id), {})
        if not isinstance(override, dict):
            raise ValidationError(details={"field": "student_overrides", "code": "invalid_type"})
        merged = deepcopy(common_data)
        merged.update(override)
        requested = _requested_plan_id(merged)
        if requested is _UNSET:
            auto_student_ids.add(attendance.student_id)
        elif requested is not None:
            explicit_plan_ids.add(requested)
        merged_by_attendance[attendance.id] = merged
    plan_filter = models.Q(id__in=explicit_plan_ids) | models.Q(
        student_id__in=auto_student_ids,
        status=TrainingPlan.Status.ACTIVE,
        start_date__lte=class_date,
        end_date__gte=class_date,
    )
    locked_plans = {
        item.id: item for item in TrainingPlan.objects.select_for_update().filter(
            model_version=TrainingPlan.ModelVersion.V2,
        ).filter(plan_filter).order_by("id")
    }
    results = []
    for attendance in attendances:
        results.append(_create_locked(
            actor=actor, company=company, schedule=schedule,
            student=students[attendance.student_id],
            attendance=attendance,
            data=merged_by_attendance[attendance.id],
            locked_plans=locked_plans,
        ))
    return results


@transaction.atomic
def update_class_record(*, actor_account_id: int, record_id: int, values: dict) -> ClassRecord:
    values = dict(values)
    scope = ClassRecord.objects.filter(id=record_id).values(
        "company_id", "schedule_id", "student_id", "attendance_id", "plan_id",
    ).first()
    if scope is None:
        raise NotFoundError(details={"resource": "class_record", "id": record_id})
    company = Company.objects.select_for_update().get(id=scope["company_id"])
    actor = _actor(actor_account_id, lock=True)
    schedule = CourseSchedule.objects.select_for_update().get(id=scope["schedule_id"])
    student = StudentProfile.objects.select_for_update().get(id=scope["student_id"])
    Attendance.objects.select_for_update().get(id=scope["attendance_id"])
    requested_plan_id = values.get("plan_id", _UNSET)
    plan_ids = {scope["plan_id"]} if scope["plan_id"] is not None else set()
    if requested_plan_id is not _UNSET and requested_plan_id is not None:
        if type(requested_plan_id) is not int or requested_plan_id < 1:
            raise ValidationError(details={"field": "plan_id", "code": "invalid_integer"})
        plan_ids.add(requested_plan_id)
    locked_plans = {
        item.id: item for item in TrainingPlan.objects.select_for_update().filter(
            model_version=TrainingPlan.ModelVersion.V2, id__in=plan_ids,
        ).order_by("id")
    }
    record = _one(
        ClassRecord.objects.select_for_update().select_related("schedule").filter(id=record_id),
        resource="class_record", object_id=record_id,
    )
    if (
        record.company_id != company.id or record.schedule_id != schedule.id
        or record.student_id != student.id
    ):
        raise ConflictError(code="class_record_scope_changed", message="课时档案归属已变化，请重试。")
    if actor.platform_role != UserAccount.PlatformRole.TRAINER or actor.id != record.trainer_id:
        raise PermissionDenied()
    plan_change = "plan_id" in values
    requested_plan_id = values.pop("plan_id", _UNSET)
    if "status" in values and record.status == ClassRecord.Status.COMPLETED and values["status"] != ClassRecord.Status.COMPLETED:
        raise ConflictError(code="class_record_completion_irreversible", message="已完成课时档案不能退回草稿。")
    if plan_change and record.status == ClassRecord.Status.COMPLETED:
        raise ConflictError(code="completed_record_plan_locked", message="已完成课时档案不能更换或解除规划关联。")
    allowed = {
        "theme", "pose_sequence", "trainer_notes", "homework", "completion_rating",
        "improvement_tags", "next_focus", "status",
    }
    if set(values) - allowed:
        raise ValidationError(details={"field": "request", "code": "unknown_field"})
    current = {field: getattr(record, field) for field in allowed}
    current.update(values)
    cleaned = _record_values(data=current, template=None)
    if plan_change:
        target = _choose_plan(
            student_id=record.student_id,
            company_id=record.company_id,
            class_date=record.class_date,
            requested_plan_id=requested_plan_id,
            locked_plans=locked_plans,
        )
        if target is None:
            record.plan = None
            record.session_number = None
        elif target.id != record.plan_id:
            record.plan = target
            record.session_number = _allocate_plan_session(target)
    for field, value in cleaned.items():
        setattr(record, field, value)
    try:
        record.full_clean()
        record.save()
    except DjangoValidationError as exc:
        raise _django_validation(exc) from None
    return record


def unlink_class_record_plan(*, actor_account_id: int, record_id: int) -> ClassRecord:
    return update_class_record(
        actor_account_id=actor_account_id,
        record_id=record_id,
        values={"plan_id": None},
    )


@transaction.atomic
def create_class_template(
    *, actor_account_id: int, name: str, scope: str, pose_sequence: dict,
    notes_template: str, company_id: int | None = None,
    course_template_id: int | None = None,
) -> ClassTemplate:
    actor = _actor(actor_account_id)
    target_company_id = company_id if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN else actor.company_id
    if target_company_id is None:
        raise ValidationError(details={"field": "company_id", "code": "required"})
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        if scope != ClassTemplate.Scope.PERSONAL:
            raise PermissionDenied()
    elif actor.platform_role in [UserAccount.PlatformRole.SUPER_ADMIN, UserAccount.PlatformRole.COMPANY_ADMIN]:
        if scope != ClassTemplate.Scope.COMPANY_SHARED:
            raise PermissionDenied()
    else:
        raise PermissionDenied()
    if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN and target_company_id != actor.company_id:
        raise PermissionDenied()
    company = _one(Company.objects.select_for_update().filter(id=target_company_id), resource="company", object_id=target_company_id)
    _assert_company_operational(company)
    course_template = None
    if course_template_id is not None:
        course_template = _one(
            CourseTemplate.objects.filter(id=course_template_id, company_id=company.id),
            resource="course_template", object_id=course_template_id,
        )
    template = ClassTemplate(
        company=company, creator=actor, name=name.strip(), scope=scope,
        course_template=course_template, pose_sequence=validate_pose_sequence(pose_sequence),
        notes_template=notes_template.strip(),
    )
    try:
        template.full_clean()
        template.save()
    except DjangoValidationError as exc:
        raise _django_validation(exc) from None
    except IntegrityError:
        raise ConflictError(code="class_template_name_conflict", message="该范围内已存在同名模板。") from None
    return template


def _template_writer(actor: UserAccount, template: ClassTemplate) -> None:
    if template.scope == ClassTemplate.Scope.PERSONAL:
        if actor.platform_role == UserAccount.PlatformRole.TRAINER and actor.id == template.creator_id:
            return
    elif template.scope == ClassTemplate.Scope.COMPANY_SHARED:
        if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
            return
        if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN and actor.company_id == template.company_id:
            return
    raise PermissionDenied()


@transaction.atomic
def update_class_template(*, actor_account_id: int, template_id: int, values: dict) -> ClassTemplate:
    actor = _actor(actor_account_id)
    template = _one(ClassTemplate.objects.select_for_update().filter(id=template_id), resource="class_template", object_id=template_id)
    _template_writer(actor, template)
    allowed = {"name", "course_template_id", "pose_sequence", "notes_template", "status"}
    if set(values) - allowed:
        raise ValidationError(details={"field": "request", "code": "unknown_field"})
    if "course_template_id" in values:
        course_id = values.pop("course_template_id")
        template.course_template = None if course_id is None else _one(
            CourseTemplate.objects.filter(id=course_id, company_id=template.company_id),
            resource="course_template", object_id=course_id,
        )
    for field, value in values.items():
        if field == "pose_sequence":
            value = validate_pose_sequence(value)
        elif isinstance(value, str):
            value = value.strip()
        setattr(template, field, value)
    try:
        template.full_clean()
        template.save()
    except DjangoValidationError as exc:
        raise _django_validation(exc) from None
    except IntegrityError:
        raise ConflictError(code="class_template_name_conflict", message="该范围内已存在同名模板。") from None
    return template


@transaction.atomic
def delete_class_template(*, actor_account_id: int, template_id: int) -> None:
    actor = _actor(actor_account_id)
    template = _one(ClassTemplate.objects.select_for_update().filter(id=template_id), resource="class_template", object_id=template_id)
    _template_writer(actor, template)
    if template.status != ClassTemplate.Status.DISABLED:
        raise ConflictError(code="class_template_must_be_disabled", message="删除课时模板前必须先停用。")
    try:
        template.delete()
    except ProtectedError:
        raise ConflictError(code="class_template_has_history", message="课时模板已有来源档案，只能停用。") from None
