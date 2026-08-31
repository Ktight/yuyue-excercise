from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import BinaryIO
from threading import Lock
from uuid import uuid4

from django.conf import settings
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.utils import timezone

from application.errors import (
    ConflictError,
    NotFoundError,
    PermissionDenied,
    ValidationError,
)
from apps.accounts.models import Role, UserAccount
from apps.accounts.selectors import locked_accounts, role_codes_for_account
from apps.people.models import Coach, Member
from apps.people.selectors import locked_coaches, locked_members
from apps.scheduling.models import Course, CourseParticipant
from apps.scheduling.selectors import locked_courses
from apps.training.models import (
    MediaStorageOperation,
    TrainingPlan,
    TrainingRecord,
    TrainingRecordMedia,
)
from apps.training.policies import (
    can_create_training_record,
    can_maintain_training_record,
    can_maintain_training_plan,
)
from apps.training.rules import (
    TrainingRecordContent,
    normalize_training_record_content,
    training_plan_content_is_present,
)
from apps.training.selectors import (
    lock_training_plans_by_ids,
    locked_training_records,
    locked_training_record_media,
    training_record_for_course,
    training_record_for_course_member,
    training_plan_for_member,
)
from application.ports import FileStoragePort, StorageUnavailableError


Clock = Callable[[], datetime]
_UNSET = object()


def _training_plan_unique_conflict(error: IntegrityError) -> bool:
    cause = error.__cause__
    table_name = TrainingPlan._meta.db_table
    if connection.vendor == "postgresql":
        diagnostics = getattr(cause, "diag", None)
        if (
            getattr(cause, "sqlstate", None) != "23505"
            or getattr(diagnostics, "table_name", None)
            != table_name
        ):
            return False
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor, table_name
            )
        member_constraints = {
            name
            for name, details in constraints.items()
            if details["unique"] and details["columns"] == ["member_id"]
        }
        return getattr(diagnostics, "constraint_name", None) in member_constraints
    if connection.vendor == "sqlite":
        return str(cause or error) == (
            f"UNIQUE constraint failed: {table_name}.member_id"
        )
    return False


def _already_exists() -> ConflictError:
    return ConflictError(
        code="training_plan_already_exists",
        message="该会员已有训练规划。",
    )


def _record_already_exists() -> ConflictError:
    return ConflictError(
        code="training_record_already_exists",
        message="该课程会员已有训练记录。",
    )


def _record_unique_conflict(error: IntegrityError) -> bool:
    cause = error.__cause__
    if connection.vendor == "postgresql":
        diagnostics = getattr(cause, "diag", None)
        return (
            getattr(cause, "sqlstate", None) == "23505"
            and getattr(diagnostics, "table_name", None)
            == "training_trainingrecord"
            and getattr(diagnostics, "constraint_name", None)
            == "training_record_course_member_uniq"
        )
    if connection.vendor == "sqlite":
        return str(cause or error) == (
            "UNIQUE constraint failed: "
            "training_trainingrecord.course_id, training_trainingrecord.member_id"
        )
    return False


def _record_content(**values) -> TrainingRecordContent:
    if any(not isinstance(value, str) for value in values.values()):
        raise ValidationError(
            code="invalid_training_record_content",
            message="训练记录内容无效。",
        )
    try:
        return normalize_training_record_content(**values)
    except ValueError:
        raise ValidationError(
            code="invalid_training_record_content",
            message="训练记录教学内容不能为空。",
        ) from None


def _record_now(clock: Clock) -> datetime:
    now = clock()
    if not timezone.is_aware(now):
        raise ValidationError(
            code="invalid_training_record_time",
            message="当前时间必须包含时区。",
        )
    return now


def _locked_record_actor(actor_account_id: int) -> tuple[UserAccount, set[str]]:
    accounts = locked_accounts(account_ids=[actor_account_id])
    if not accounts or not accounts[0].is_active:
        raise PermissionDenied()
    actor = accounts[0]
    return actor, set(role_codes_for_account(account=actor))


def _locked_course(course_id: int) -> Course:
    courses = locked_courses(course_ids=[course_id])
    if not courses:
        raise NotFoundError(details={"resource": "course", "id": course_id})
    return courses[0]


def _locked_course_coach(course: Course) -> Coach:
    coaches = locked_coaches(coach_ids=[course.coach_id])
    if not coaches:
        raise NotFoundError(details={"resource": "coach", "id": course.coach_id})
    return coaches[0]


def _locked_course_member(*, course: Course, member_id: int) -> Member:
    members = locked_members(member_ids=[member_id])
    member = members[0] if members else None
    participates = (
        member is not None
        and (
            course.member_id == member.id
            or course.participant_links.filter(
                member_id=member.id,
                status=CourseParticipant.Status.BOOKED,
            ).exists()
        )
    )
    if not participates:
        raise ConflictError(
            code="member_not_in_course",
            message="该会员不属于本节课程。",
        )
    return member


def _require_record_writer(
    *, actor: UserAccount, role_codes: set[str], course: Course, coach: Coach
) -> None:
    if Role.Code.COACH not in role_codes or coach.account_id != actor.id:
        raise PermissionDenied()
    if coach.status != Coach.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="教练档案已停用。")
    if course.schedule_status == Course.ScheduleStatus.CANCELLED:
        raise ConflictError(code="course_cancelled", message="已取消课程不能维护训练记录。")


@transaction.atomic
def create_training_record(
    *,
    actor_account_id: int,
    course_id: int,
    member_id: int | None = None,
    action_teaching: str,
    exercise_rationale: str,
    diet_guidance: str,
    completion_notes: str,
    follow_up_advice: str,
    clock: Clock = timezone.now,
) -> TrainingRecord:
    content = _record_content(
        action_teaching=action_teaching,
        exercise_rationale=exercise_rationale,
        diet_guidance=diet_guidance,
        completion_notes=completion_notes,
        follow_up_advice=follow_up_advice,
    )
    actor, role_codes = _locked_record_actor(actor_account_id)
    course = _locked_course(course_id)
    coach = _locked_course_coach(course)
    _require_record_writer(
        actor=actor, role_codes=role_codes, course=course, coach=coach
    )
    member = _locked_course_member(
        course=course,
        member_id=member_id if member_id is not None else course.member_id,
    )
    now = _record_now(clock)
    if now < course.starts_at:
        raise ConflictError(code="course_not_started", message="课程尚未开始。")
    if not can_create_training_record(
        role_codes=role_codes,
        account_is_active=actor.is_active,
        has_bound_coach=coach.account_id == actor.id,
        coach_is_active=coach.status == Coach.Status.ACTIVE,
        is_course_coach=course.coach_id == coach.id,
        course_is_cancelled=course.schedule_status == Course.ScheduleStatus.CANCELLED,
        starts_at=course.starts_at,
        now=now,
    ):
        raise PermissionDenied()
    if training_record_for_course_member(
        course_id=course.id,
        member_id=member.id,
    ) is not None:
        raise _record_already_exists()
    try:
        with transaction.atomic():
            return TrainingRecord.objects.create(
                course=course,
                member=member,
                **content.__dict__,
            )
    except IntegrityError as error:
        if _record_unique_conflict(error):
            raise _record_already_exists() from None
        raise


@transaction.atomic
def update_training_record(
    *,
    actor_account_id: int,
    record_id: int,
    action_teaching: str | object = _UNSET,
    exercise_rationale: str | object = _UNSET,
    diet_guidance: str | object = _UNSET,
    completion_notes: str | object = _UNSET,
    follow_up_advice: str | object = _UNSET,
) -> TrainingRecord:
    supplied = {
        name: value
        for name, value in {
            "action_teaching": action_teaching,
            "exercise_rationale": exercise_rationale,
            "diet_guidance": diet_guidance,
            "completion_notes": completion_notes,
            "follow_up_advice": follow_up_advice,
        }.items()
        if value is not _UNSET
    }
    if not supplied:
        raise ValidationError(
            code="invalid_training_record_content",
            message="至少需要提供一个训练记录字段。",
        )
    if any(not isinstance(value, str) for value in supplied.values()):
        raise ValidationError(
            code="invalid_training_record_content",
            message="训练记录内容无效。",
        )

    actor, role_codes = _locked_record_actor(actor_account_id)
    snapshot = TrainingRecord.objects.filter(id=record_id).values("course_id").first()
    if snapshot is None:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})

    course = _locked_course(snapshot["course_id"])
    coach = _locked_course_coach(course)
    records = locked_training_records(record_ids=[record_id])
    if not records or records[0].course_id != course.id:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})
    record = records[0]
    _require_record_writer(
        actor=actor, role_codes=role_codes, course=course, coach=coach
    )
    if not can_maintain_training_record(
        role_codes=role_codes,
        account_is_active=actor.is_active,
        has_bound_coach=coach.account_id == actor.id,
        coach_is_active=coach.status == Coach.Status.ACTIVE,
        is_course_coach=course.coach_id == coach.id,
        course_is_cancelled=course.schedule_status == Course.ScheduleStatus.CANCELLED,
    ):
        raise PermissionDenied()

    merged = {
        name: supplied.get(name, getattr(record, name))
        for name in (
            "action_teaching",
            "exercise_rationale",
            "diet_guidance",
            "completion_notes",
            "follow_up_advice",
        )
    }
    normalized = _record_content(**merged)
    for name in supplied:
        setattr(record, name, getattr(normalized, name))
    record.save(update_fields=[*supplied, "updated_at"])
    return record


@transaction.atomic
def put_training_plan(
    *, actor_account_id: int, member_id: int, content: str
) -> TrainingPlan:
    if not isinstance(content, str) or not training_plan_content_is_present(content):
        raise ValidationError(
            code="invalid_training_plan_content",
            message="训练规划内容不能为空。",
        )

    member_snapshot = (
        Member.objects.filter(id=member_id)
        .values("current_coach_id")
        .first()
    )
    if member_snapshot is None:
        raise NotFoundError(details={"resource": "member", "id": member_id})
    coach_id = member_snapshot["current_coach_id"]
    coach_account_id = (
        Coach.objects.filter(id=coach_id)
        .values_list("account_id", flat=True)
        .first()
        if coach_id is not None
        else None
    )
    plan_snapshot = training_plan_for_member(member_id=member_id)

    account_ids = {
        value for value in (actor_account_id, coach_account_id) if value is not None
    }
    accounts = {
        account.id: account
        for account in locked_accounts(account_ids=account_ids)
    }
    actor = accounts.get(actor_account_id)
    if actor is None or not actor.is_active:
        raise PermissionDenied()
    role_codes = set(role_codes_for_account(account=actor))
    if Role.Code.COACH not in role_codes:
        raise PermissionDenied()

    coaches = {
        coach.id: coach
        for coach in locked_coaches(
            coach_ids=[coach_id] if coach_id is not None else []
        )
    }
    members = {
        member.id: member for member in locked_members(member_ids=[member_id])
    }
    member = members.get(member_id)
    if member is None:
        raise NotFoundError(details={"resource": "member", "id": member_id})
    if member.current_coach_id != coach_id:
        raise ConflictError(
            code="member_assignment_changed",
            message="会员当前教练已变化。",
        )
    if coach_id is None:
        raise ConflictError(
            code="member_current_coach_required",
            message="会员尚未分配当前教练。",
        )
    coach = coaches.get(coach_id)
    if coach is None or coach.account_id != actor.id:
        raise PermissionDenied()

    if not can_maintain_training_plan(
        role_codes=role_codes,
        account_is_active=actor.is_active,
        coach_is_active=coach.status == Coach.Status.ACTIVE,
        member_is_active=member.status == Member.Status.ACTIVE,
        is_current_coach=member.current_coach_id == coach.id,
    ):
        if Role.Code.COACH not in role_codes:
            raise PermissionDenied()
        raise ConflictError(
            code="profile_inactive",
            message="人员档案当前不可用。",
        )

    current_plan = training_plan_for_member(member_id=member.id)
    if plan_snapshot is None:
        if current_plan is not None:
            raise _already_exists()
        try:
            with transaction.atomic():
                return TrainingPlan.objects.create(member=member, content=content)
        except IntegrityError as error:
            if _training_plan_unique_conflict(error):
                raise _already_exists() from None
            raise

    locked_plans = {
        plan.id: plan
        for plan in lock_training_plans_by_ids(plan_ids=[plan_snapshot.id])
    }
    plan = locked_plans.get(plan_snapshot.id)
    if plan is None or plan.member_id != member.id:
        raise ConflictError(
            code="training_plan_changed",
            message="训练规划已变化。",
        )
    plan.content = content
    plan.save(update_fields=["content", "updated_at"])
    return plan


def _validate_media_input(*, media_type, storage_key, original_filename, file_size, sort_order):
    if (
        media_type not in TrainingRecordMedia.MediaType.values
        or not isinstance(storage_key, str) or not storage_key
        or not isinstance(original_filename, str) or not original_filename
        or type(file_size) is not int or file_size < 0
        or type(sort_order) is not int or sort_order < 0
    ):
        raise ValidationError(code="invalid_training_media", message="Invalid media metadata.")


def _locked_media_context(*, actor_account_id: int, record_id: int):
    actor, role_codes = _locked_record_actor(actor_account_id)
    snapshot = TrainingRecord.objects.filter(id=record_id).values("course_id").first()
    if snapshot is None:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})
    course = _locked_course(snapshot["course_id"])
    coach = _locked_course_coach(course)
    records = locked_training_records(record_ids=[record_id])
    if not records or records[0].course_id != course.id:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})
    _require_record_writer(actor=actor, role_codes=role_codes, course=course, coach=coach)
    return actor, records[0]


@transaction.atomic
def validate_training_record_media_upload(
    *, actor_account_id: int, record_id: int
) -> None:
    _locked_media_context(
        actor_account_id=actor_account_id,
        record_id=record_id,
    )


@transaction.atomic
def add_training_record_media(
    *, actor_account_id: int, record_id: int, media_type: str,
    storage_key: str, original_filename: str, file_size: int, sort_order: int = 0,
) -> TrainingRecordMedia:
    _validate_media_input(
        media_type=media_type, storage_key=storage_key,
        original_filename=original_filename, file_size=file_size, sort_order=sort_order,
    )
    actor, record = _locked_media_context(actor_account_id=actor_account_id, record_id=record_id)
    if MediaStorageOperation.objects.filter(
        operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
        storage_key=storage_key,
    ).exists():
        raise ConflictError(
            code="media_operation_in_progress",
            message="媒体存储操作正在处理中。",
        )
    return TrainingRecordMedia.objects.create(
        record=record, media_type=media_type, storage_key=storage_key,
        original_filename=original_filename, file_size=file_size,
        uploaded_by=actor, sort_order=sort_order,
    )


@transaction.atomic
def reorder_training_record_media(
    *, actor_account_id: int, record_id: int, media_ids
) -> tuple[TrainingRecordMedia, ...]:
    if not isinstance(media_ids, (list, tuple)) or any(type(value) is not int for value in media_ids):
        raise ValidationError(code="invalid_media_order", message="Invalid media order.")
    requested = tuple(media_ids)
    if len(requested) != len(set(requested)):
        raise ValidationError(code="invalid_media_order", message="Media order must be complete and unique.")
    _, record = _locked_media_context(actor_account_id=actor_account_id, record_id=record_id)
    current_ids = tuple(
        TrainingRecordMedia.objects.filter(record_id=record.id)
        .order_by("id").values_list("id", flat=True)
    )
    media = locked_training_record_media(media_ids=current_ids)
    if any(
        item.storage_state != TrainingRecordMedia.StorageState.READY
        for item in media
    ):
        raise ConflictError(
            code="media_operation_in_progress",
            message="媒体存储操作正在处理中。",
        )
    if len(requested) != len(current_ids) or set(requested) != set(current_ids):
        raise ValidationError(code="invalid_media_order", message="Media order must cover this record exactly.")
    by_id = {item.id: item for item in media}
    ordered = tuple(by_id[media_id] for media_id in requested)
    for sort_order, item in enumerate(ordered):
        item.sort_order = sort_order
        item.save(update_fields=["sort_order", "updated_at"])
    return ordered


@transaction.atomic
def request_delete_media(
    *, actor_account_id: int, record_id: int, media_id: int, storage: FileStoragePort,
) -> None:
    _, record = _locked_media_context(actor_account_id=actor_account_id, record_id=record_id)
    media = locked_training_record_media(media_ids=[media_id])
    if not media or media[0].record_id != record.id:
        raise NotFoundError(details={"resource": "training_record_media", "id": media_id})
    raise ConflictError(
        code="media_storage_unavailable",
        message="Media cleanup is unavailable; nothing was deleted.",
    )


_MEDIA_TYPE_BY_CONTENT_TYPE = {
    "image/jpeg": TrainingRecordMedia.MediaType.IMAGE,
    "image/png": TrainingRecordMedia.MediaType.IMAGE,
    "image/webp": TrainingRecordMedia.MediaType.IMAGE,
    "video/mp4": TrainingRecordMedia.MediaType.VIDEO,
    "video/quicktime": TrainingRecordMedia.MediaType.VIDEO,
}
_MEDIA_LEASE = timedelta(minutes=1)
_SQLITE_MEDIA_LOCKS: dict[int, Lock] = {}
_SQLITE_MEDIA_LOCKS_GUARD = Lock()
_POSTGRES_BIGINT_MAX = (1 << 63) - 1


def _media_operation_advisory_key(operation_id: int) -> int:
    if type(operation_id) is not int or not 1 <= operation_id <= _POSTGRES_BIGINT_MAX:
        raise ValueError("operation_id must be a positive signed-bigint integer")
    return -operation_id


@contextmanager
def _media_operation_barrier(operation_id: int, *, wait: bool):
    """Hold one operation's single-flight barrier across external storage I/O."""
    advisory_key = _media_operation_advisory_key(operation_id)
    if connection.vendor == "postgresql":
        connection.ensure_connection()
        raw_connection = connection.connection
        with connection.cursor() as cursor:
            if wait:
                cursor.execute("SELECT pg_advisory_lock(%s)", [advisory_key])
                acquired = True
            else:
                cursor.execute("SELECT pg_try_advisory_lock(%s)", [advisory_key])
                acquired = cursor.fetchone()[0]
        try:
            yield acquired
        finally:
            if acquired and connection.connection is raw_connection and not raw_connection.closed:
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_advisory_unlock(%s)", [advisory_key])
                except DatabaseError:
                    connection.close()
        return

    with _SQLITE_MEDIA_LOCKS_GUARD:
        keyed_lock = _SQLITE_MEDIA_LOCKS.setdefault(operation_id, Lock())
    acquired = keyed_lock.acquire(blocking=wait)
    try:
        yield acquired
    finally:
        if acquired:
            keyed_lock.release()


def _media_operation_lease_is_current(
    *, operation_id: int, expected_lease_until: datetime
) -> bool:
    with transaction.atomic():
        operation = MediaStorageOperation.objects.select_for_update().filter(
            id=operation_id
        ).first()
        return (
            operation is not None
            and operation.state == MediaStorageOperation.State.PROCESSING
            and operation.next_attempt_at == expected_lease_until
        )


def _media_error(code: str, message: str) -> ConflictError:
    return ConflictError(code=code, message=message)


def _aware_media_now(clock: Clock) -> datetime:
    now = clock()
    if not timezone.is_aware(now):
        raise ValidationError(
            code="invalid_training_media", message="当前时间必须包含时区。"
        )
    return now


def _validate_upload_file(
    *, stream: BinaryIO, file_size: int, content_type: str, original_filename: str
) -> str:
    config = settings.MEDIA_STORAGE
    if type(file_size) is not int or file_size <= 0:
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    if file_size > config.max_file_bytes:
        raise ValidationError(
            code="media_file_too_large", message="媒体文件超过大小限制。"
        )
    if (
        not isinstance(content_type, str)
        or content_type not in config.allowed_mime_types
        or content_type not in _MEDIA_TYPE_BY_CONTENT_TYPE
        or not isinstance(original_filename, str)
        or not original_filename.strip()
    ):
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    try:
        position = stream.tell()
        header = stream.read(16)
        stream.seek(position)
    except (AttributeError, OSError):
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。") from None
    detected = None
    if header.startswith(b"\xff\xd8\xff"):
        detected = "image/jpeg"
    elif header.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = "image/png"
    elif len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        detected = "image/webp"
    elif len(header) >= 12 and header[4:8] == b"ftyp":
        detected = "video/quicktime" if header[8:12] == b"qt  " else "video/mp4"
    if detected != content_type:
        raise ValidationError(code="invalid_media_file", message="媒体文件无效。")
    return _MEDIA_TYPE_BY_CONTENT_TYPE[content_type]


def _retry_at(*, attempts: int, now: datetime) -> datetime:
    return now + timedelta(seconds=min(30 * (2 ** max(attempts - 1, 0)), 3600))


def _mark_media_operation_failed(
    *, operation_id: int, error_code: str, clock: Clock,
    expected_lease_until: datetime | None = None,
) -> bool:
    now = _aware_media_now(clock)
    with transaction.atomic():
        operation = MediaStorageOperation.objects.select_for_update().get(id=operation_id)
        if (
            expected_lease_until is not None
            and operation.next_attempt_at != expected_lease_until
        ):
            return False
        operation.attempts += 1
        operation.state = MediaStorageOperation.State.PENDING
        operation.next_attempt_at = _retry_at(attempts=operation.attempts, now=now)
        operation.last_error = error_code
        operation.save(
            update_fields=[
                "attempts", "state", "next_attempt_at", "last_error", "updated_at"
            ]
        )
        return True


def _prepare_media_upload(
    *, actor_account_id: int, record_id: int, clock: Clock
) -> tuple[int, str, datetime]:
    now = _aware_media_now(clock)
    with transaction.atomic():
        _, record = _locked_media_context(
            actor_account_id=actor_account_id, record_id=record_id
        )
        media_count = TrainingRecordMedia.objects.filter(record_id=record.id).count()
        intent_count = MediaStorageOperation.objects.filter(
            record_id=record.id,
            operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
        ).count()
        if media_count + intent_count >= settings.MEDIA_STORAGE.max_items_per_record:
            raise _media_error("media_limit_reached", "该训练记录的媒体数量已达上限。")
        storage_key = f"training-records/{record.id}/{uuid4().hex}"
        lease_until = now + _MEDIA_LEASE
        operation = MediaStorageOperation.objects.create(
            operation_type=MediaStorageOperation.OperationType.UPLOAD_CLEANUP,
            state=MediaStorageOperation.State.PROCESSING,
            record=record,
            storage_key=storage_key,
            next_attempt_at=lease_until,
        )
        return operation.id, storage_key, lease_until


def _finalize_media_upload(
    *, operation_id: int, actor_account_id: int, record_id: int,
    media_type: str, original_filename: str, file_size: int,
    expected_lease_until: datetime | None = None,
) -> TrainingRecordMedia:
    with transaction.atomic():
        operation = MediaStorageOperation.objects.select_for_update().get(id=operation_id)
        actor, record = _locked_media_context(
            actor_account_id=actor_account_id, record_id=record_id
        )
        if (
            operation.operation_type != MediaStorageOperation.OperationType.UPLOAD_CLEANUP
            or operation.record_id != record.id
            or (
                expected_lease_until is not None
                and operation.next_attempt_at != expected_lease_until
            )
        ):
            raise _media_error("media_operation_changed", "媒体存储操作已变化。")
        if TrainingRecordMedia.objects.filter(record_id=record.id).count() >= settings.MEDIA_STORAGE.max_items_per_record:
            raise _media_error("media_limit_reached", "该训练记录的媒体数量已达上限。")
        media = TrainingRecordMedia.objects.create(
            record=record,
            media_type=media_type,
            storage_key=operation.storage_key,
            original_filename=original_filename.strip(),
            file_size=file_size,
            uploaded_by=actor,
            sort_order=TrainingRecordMedia.objects.filter(record_id=record.id).count(),
        )
        operation.delete()
        return media


def upload_training_record_media(
    *, actor_account_id: int, record_id: int, stream: BinaryIO,
    file_size: int, content_type: str, original_filename: str,
    storage: FileStoragePort, clock: Clock = timezone.now,
) -> TrainingRecordMedia:
    media_type = _validate_upload_file(
        stream=stream,
        file_size=file_size,
        content_type=content_type,
        original_filename=original_filename,
    )
    operation_id, storage_key, lease_until = _prepare_media_upload(
        actor_account_id=actor_account_id, record_id=record_id, clock=clock
    )
    with _media_operation_barrier(operation_id, wait=True):
        if not _media_operation_lease_is_current(
            operation_id=operation_id, expected_lease_until=lease_until
        ):
            raise _media_error("media_operation_changed", "媒体存储操作已变化。")
        try:
            storage.put(
                storage_key=storage_key,
                stream=stream,
                size=file_size,
                content_type=content_type,
            )
        except StorageUnavailableError:
            _mark_media_operation_failed(
                operation_id=operation_id,
                error_code="media_storage_unavailable",
                clock=clock,
                expected_lease_until=lease_until,
            )
            raise _media_error("media_storage_unavailable", "媒体存储暂时不可用。") from None
        try:
            return _finalize_media_upload(
                operation_id=operation_id,
                actor_account_id=actor_account_id,
                record_id=record_id,
                media_type=media_type,
                original_filename=original_filename,
                file_size=file_size,
                expected_lease_until=lease_until,
            )
        except DatabaseError:
            raise _media_error(
                "media_persistence_unavailable", "媒体持久化暂时不可用。"
            ) from None


def _media_delete_operation_unique_conflict(error: IntegrityError) -> bool:
    cause = error.__cause__
    if connection.vendor == "postgresql":
        diagnostics = getattr(cause, "diag", None)
        return (
            getattr(cause, "sqlstate", None) == "23505"
            and getattr(diagnostics, "table_name", None)
            == "training_mediastorageoperation"
            and getattr(diagnostics, "constraint_name", None)
            in {"training_op_delete_media_uniq", "training_op_type_key_uniq"}
        )
    if connection.vendor == "sqlite":
        return str(cause or error) in {
            "UNIQUE constraint failed: training_mediastorageoperation.media_id",
            (
                "UNIQUE constraint failed: "
                "training_mediastorageoperation.operation_type, "
                "training_mediastorageoperation.storage_key"
            ),
        }
    return False


def _prepare_media_delete(
    *, actor_account_id: int, record_id: int, media_id: int, clock: Clock
) -> tuple[int, str, datetime]:
    now = _aware_media_now(clock)
    with transaction.atomic():
        _, record = _locked_media_context(
            actor_account_id=actor_account_id, record_id=record_id
        )
        media_rows = locked_training_record_media(media_ids=[media_id])
        if not media_rows or media_rows[0].record_id != record.id:
            raise NotFoundError(
                details={"resource": "training_record_media", "id": media_id}
            )
        media = media_rows[0]
        if media.storage_state != TrainingRecordMedia.StorageState.READY:
            raise _media_error(
                "media_operation_in_progress", "媒体存储操作正在处理中。"
            )
        media.storage_state = TrainingRecordMedia.StorageState.PENDING_DELETE
        media.save(update_fields=["storage_state", "updated_at"])
        try:
            lease_until = now + _MEDIA_LEASE
            operation = MediaStorageOperation.objects.create(
                operation_type=MediaStorageOperation.OperationType.DELETE,
                state=MediaStorageOperation.State.PROCESSING,
                record=record,
                media=media,
                storage_key=media.storage_key,
                next_attempt_at=lease_until,
            )
        except IntegrityError as error:
            if _media_delete_operation_unique_conflict(error):
                raise _media_error(
                    "media_operation_in_progress", "媒体存储操作正在处理中。"
                ) from None
            raise
        return operation.id, operation.storage_key, lease_until


def _finalize_media_delete(
    *, operation_id: int, expected_lease_until: datetime | None = None
) -> None:
    with transaction.atomic():
        operation = MediaStorageOperation.objects.select_for_update().get(id=operation_id)
        media_rows = locked_training_record_media(media_ids=[operation.media_id])
        if not media_rows:
            raise _media_error("media_operation_changed", "媒体存储操作已变化。")
        media = media_rows[0]
        if (
            operation.operation_type != MediaStorageOperation.OperationType.DELETE
            or operation.record_id != media.record_id
            or operation.storage_key != media.storage_key
            or media.storage_state != TrainingRecordMedia.StorageState.PENDING_DELETE
            or (
                expected_lease_until is not None
                and operation.next_attempt_at != expected_lease_until
            )
        ):
            raise _media_error("media_operation_changed", "媒体存储操作已变化。")
        operation.delete()
        media.delete()


def delete_training_record_media(
    *, actor_account_id: int, record_id: int, media_id: int,
    storage: FileStoragePort, clock: Clock = timezone.now,
) -> None:
    operation_id, storage_key, lease_until = _prepare_media_delete(
        actor_account_id=actor_account_id,
        record_id=record_id,
        media_id=media_id,
        clock=clock,
    )
    with _media_operation_barrier(operation_id, wait=True):
        if not _media_operation_lease_is_current(
            operation_id=operation_id, expected_lease_until=lease_until
        ):
            raise _media_error("media_operation_changed", "媒体存储操作已变化。")
        try:
            storage.delete(storage_key=storage_key)
        except StorageUnavailableError:
            _mark_media_operation_failed(
                operation_id=operation_id,
                error_code="media_storage_unavailable",
                clock=clock,
                expected_lease_until=lease_until,
            )
            raise _media_error("media_storage_unavailable", "媒体存储暂时不可用。") from None
        try:
            _finalize_media_delete(
                operation_id=operation_id, expected_lease_until=lease_until
            )
        except DatabaseError:
            raise _media_error(
                "media_persistence_unavailable", "媒体持久化暂时不可用。"
            ) from None
