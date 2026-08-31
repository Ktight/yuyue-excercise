from dataclasses import dataclass
from datetime import datetime, timezone as datetime_timezone

from django.conf import settings
from django.utils import timezone

from application.errors import ApplicationError, NotFoundError, PermissionDenied, ValidationError
from application.ports import FileStoragePort, StorageUnavailableError
from apps.accounts.models import Role, UserAccount
from apps.accounts.selectors import role_codes_for_account
from apps.people.models import Coach, Member
from apps.people.selectors import coach_for_account, member_for_account
from apps.scheduling.rules import course_display_status
from apps.training.models import TrainingPlan, TrainingRecord, TrainingRecordMedia
from apps.training.selectors import (
    media_for_record_scope,
    media_item_for_record_scope,
    training_record_for_course_member_scope,
    training_record_for_course_scope,
    training_record_for_scope,
    training_records_for_scope,
)


@dataclass(frozen=True)
class TrainingPlanView:
    id: int
    member_id: int
    content: str
    created_at: object
    updated_at: object


@dataclass(frozen=True)
class TrainingRecordMediaView:
    id: int
    media_type: str
    access_url: str
    expires_at: datetime
    original_filename: str
    file_size: int
    uploaded_by_id: int
    uploaded_at: datetime
    updated_at: datetime
    sort_order: int


@dataclass(frozen=True)
class TrainingRecordView:
    id: int
    course_id: int
    coach_id: int
    coach_name: str
    member_id: int
    member_name: str
    venue_id: int
    venue_name: str
    starts_at: datetime
    ends_at: datetime
    schedule_status: str
    display_status: str
    action_teaching: str
    exercise_rationale: str
    diet_guidance: str
    completion_notes: str
    follow_up_advice: str
    created_at: datetime
    updated_at: datetime
    media: tuple[TrainingRecordMediaView, ...]


def _actor(account_id: int) -> tuple[UserAccount, set[str]]:
    try:
        account = UserAccount.objects.get(id=account_id)
    except UserAccount.DoesNotExist:
        raise PermissionDenied() from None
    if not account.is_active:
        raise PermissionDenied()
    return account, set(role_codes_for_account(account=account))


def _view(plan: TrainingPlan) -> TrainingPlanView:
    return TrainingPlanView(
        id=plan.id,
        member_id=plan.member_id,
        content=plan.content,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


def list_training_plans(*, actor_account_id: int) -> tuple[TrainingPlanView, ...]:
    account, roles = _actor(actor_account_id)
    queryset = TrainingPlan.objects.filter(
        model_version=TrainingPlan.ModelVersion.LEGACY,
    ).select_related("member", "member__current_coach").order_by("id")
    if Role.Code.OWNER in roles:
        pass
    elif Role.Code.COACH in roles:
        queryset = queryset.filter(
            member__current_coach__account_id=account.id,
            member__current_coach__status=Coach.Status.ACTIVE,
            member__status=Member.Status.ACTIVE,
        )
    elif Role.Code.MEMBER in roles:
        queryset = queryset.filter(member__account_id=account.id)
    else:
        queryset = queryset.none()
    return tuple(_view(plan) for plan in queryset)


def get_training_plan(
    *, actor_account_id: int, member_id: int
) -> TrainingPlanView:
    for plan in list_training_plans(actor_account_id=actor_account_id):
        if plan.member_id == member_id:
            return plan
    raise NotFoundError(
        details={"resource": "training_plan", "member_id": member_id}
    )


def _record_identity(account_id: int):
    account, roles = _actor(account_id)
    coach = coach_for_account(account_id=account.id)
    member = member_for_account(account_id=account.id)
    return account, roles, coach, member


def _record_now(now: datetime) -> datetime:
    if not timezone.is_aware(now):
        raise ValidationError(
            code="invalid_training_record_time",
            message="当前时间必须包含时区。",
        )
    return now


class MediaStorageUnavailable(ApplicationError):
    code = "media_storage_unavailable"
    default_message = "媒体存储暂不可用。"


def _media_ttl(value: int | None) -> int:
    result = value if value is not None else settings.MEDIA_STORAGE.get_url_ttl_seconds
    if type(result) is not int or result < 1:
        raise ValueError("Media access URL TTL must be a positive integer.")
    return result


def _media_view(
    media: TrainingRecordMedia,
    *,
    storage: FileStoragePort | None,
    url_ttl_seconds: int,
) -> TrainingRecordMediaView:
    if storage is None:
        raise MediaStorageUnavailable()
    try:
        access = storage.temporary_get_url(
            storage_key=media.storage_key,
            ttl_seconds=url_ttl_seconds,
        )
    except StorageUnavailableError:
        raise MediaStorageUnavailable() from None
    if not isinstance(access.access_url, str) or not access.access_url or not timezone.is_aware(access.expires_at):
        raise MediaStorageUnavailable()
    return TrainingRecordMediaView(
        id=media.id,
        media_type=media.media_type,
        access_url=access.access_url,
        expires_at=access.expires_at.astimezone(datetime_timezone.utc),
        original_filename=media.original_filename,
        file_size=media.file_size,
        uploaded_by_id=media.uploaded_by_id,
        uploaded_at=media.uploaded_at,
        updated_at=media.updated_at,
        sort_order=media.sort_order,
    )


def _record_view(
    record: TrainingRecord,
    now: datetime,
    *,
    storage: FileStoragePort | None,
    url_ttl_seconds: int,
) -> TrainingRecordView:
    course = record.course
    media = record.media_items.filter(
        storage_state=TrainingRecordMedia.StorageState.READY
    ).order_by("sort_order", "uploaded_at", "id")
    return TrainingRecordView(
        id=record.id,
        course_id=course.id,
        coach_id=course.coach_id,
        coach_name=course.coach.name,
        member_id=record.member_id,
        member_name=record.member.name,
        venue_id=course.venue_id,
        venue_name=course.venue.name,
        starts_at=course.starts_at,
        ends_at=course.ends_at,
        schedule_status=course.schedule_status,
        display_status=course_display_status(
            schedule_status=course.schedule_status,
            starts_at=course.starts_at,
            ends_at=course.ends_at,
            now=now,
        ).value,
        action_teaching=record.action_teaching,
        exercise_rationale=record.exercise_rationale,
        diet_guidance=record.diet_guidance,
        completion_notes=record.completion_notes,
        follow_up_advice=record.follow_up_advice,
        created_at=record.created_at,
        updated_at=record.updated_at,
        media=tuple(
            _media_view(item, storage=storage, url_ttl_seconds=url_ttl_seconds)
            for item in media
        ),
    )


def list_training_records(
    *, actor_account_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> tuple[TrainingRecordView, ...]:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    records = training_records_for_scope(
        role_codes=roles,
        account_is_active=account.is_active,
        coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE),
        now=now,
    ).select_related("course", "member")
    ttl = _media_ttl(url_ttl_seconds)
    return tuple(
        _record_view(record, now, storage=storage, url_ttl_seconds=ttl)
        for record in records
    )


def get_training_record(
    *, actor_account_id: int, record_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> TrainingRecordView:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    record = training_record_for_scope(
        record_id=record_id,
        role_codes=roles,
        account_is_active=account.is_active,
        coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE),
        now=now,
    )
    if record is None:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})
    return _record_view(
        record, now, storage=storage, url_ttl_seconds=_media_ttl(url_ttl_seconds)
    )


def get_training_record_for_course(
    *, actor_account_id: int, course_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> TrainingRecordView:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    record = training_record_for_course_scope(
        course_id=course_id,
        role_codes=roles,
        account_is_active=account.is_active,
        coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE),
        now=now,
    )
    if record is None:
        raise NotFoundError(
            details={"resource": "training_record", "course_id": course_id}
        )
    return _record_view(
        record, now, storage=storage, url_ttl_seconds=_media_ttl(url_ttl_seconds)
    )


def get_training_record_for_course_member(
    *, actor_account_id: int, course_id: int, target_member_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> TrainingRecordView:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    record = training_record_for_course_member_scope(
        course_id=course_id,
        target_member_id=target_member_id,
        role_codes=roles,
        account_is_active=account.is_active,
        coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE),
        now=now,
    )
    if record is None:
        raise NotFoundError(details={
            "resource": "training_record",
            "course_id": course_id,
            "member_id": target_member_id,
        })
    return _record_view(
        record, now, storage=storage, url_ttl_seconds=_media_ttl(url_ttl_seconds)
    )


def list_training_record_media(
    *, actor_account_id: int, record_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> tuple[TrainingRecordMediaView, ...]:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    visible_record = training_record_for_scope(
        record_id=record_id, role_codes=roles, account_is_active=account.is_active,
        coach_id=coach.id if coach else None, member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE), now=now,
    )
    if visible_record is None:
        raise NotFoundError(details={"resource": "training_record", "id": record_id})
    items = media_for_record_scope(
        record_id=record_id, role_codes=roles, account_is_active=account.is_active,
        coach_id=coach.id if coach else None, member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE), now=now,
    )
    ttl = _media_ttl(url_ttl_seconds)
    return tuple(
        _media_view(item, storage=storage, url_ttl_seconds=ttl) for item in items
    )


def get_training_record_media(
    *, actor_account_id: int, record_id: int, media_id: int, now: datetime,
    storage: FileStoragePort | None = None,
    url_ttl_seconds: int | None = None,
) -> TrainingRecordMediaView:
    account, roles, coach, member = _record_identity(actor_account_id)
    now = _record_now(now)
    item = media_item_for_record_scope(
        record_id=record_id, media_id=media_id, role_codes=roles,
        account_is_active=account.is_active, coach_id=coach.id if coach else None,
        member_id=member.id if member else None,
        coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
        member_is_active=bool(member and member.status == Member.Status.ACTIVE), now=now,
    )
    if item is None:
        raise NotFoundError(details={"resource": "training_record_media", "id": media_id})
    return _media_view(
        item, storage=storage, url_ttl_seconds=_media_ttl(url_ttl_seconds)
    )
