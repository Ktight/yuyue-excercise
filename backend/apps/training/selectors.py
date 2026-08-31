from collections.abc import Collection, Iterable
from datetime import datetime

from django.db import connection
from django.db.models import F, Q, QuerySet

from apps.accounts.models import Role
from apps.scheduling.selectors import courses_for_scope
from apps.training.models import (
    MediaStorageOperation,
    TrainingPlan,
    TrainingRecord,
    TrainingRecordMedia,
)


def training_plan_for_member(*, member_id: int) -> TrainingPlan | None:
    return TrainingPlan.objects.filter(
        model_version=TrainingPlan.ModelVersion.LEGACY,
        member_id=member_id,
    ).first()


def lock_training_plans_by_ids(*, plan_ids: Iterable[int]) -> list[TrainingPlan]:
    ordered_ids = sorted(set(plan_ids))
    return list(
        TrainingPlan.objects.select_for_update()
        .filter(id__in=ordered_ids)
        .order_by("id")
    )


def training_record_for_course(*, course_id: int) -> TrainingRecord | None:
    return TrainingRecord.objects.filter(
        course_id=course_id,
        member_id=F("course__member_id"),
    ).first()


def training_record_for_course_member(
    *, course_id: int, member_id: int
) -> TrainingRecord | None:
    return TrainingRecord.objects.filter(
        course_id=course_id,
        member_id=member_id,
    ).first()


def has_training_record(*, course_id: int) -> bool:
    return TrainingRecord.objects.filter(course_id=course_id).exists()


def locked_training_records(
    *, record_ids: Iterable[int]
) -> tuple[TrainingRecord, ...]:
    ids = sorted(set(record_ids))
    return tuple(
        TrainingRecord.objects.select_for_update()
        .filter(id__in=ids)
        .order_by("id")
    )


def locked_training_record_media(
    *, media_ids: Iterable[int]
) -> tuple[TrainingRecordMedia, ...]:
    ids = sorted(set(media_ids))
    return tuple(
        TrainingRecordMedia.objects.select_for_update()
        .filter(id__in=ids)
        .order_by("id")
    )


def locked_media_storage_operations(
    *, operation_ids: Iterable[int]
) -> tuple[MediaStorageOperation, ...]:
    ids = sorted(set(operation_ids))
    return tuple(
        MediaStorageOperation.objects.select_for_update()
        .filter(id__in=ids)
        .order_by("id")
    )


def due_media_storage_operations(
    *, now: datetime, limit: int
) -> tuple[MediaStorageOperation, ...]:
    if limit <= 0:
        return ()
    due = (
        Q(state=MediaStorageOperation.State.PENDING)
        & (Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=now))
    ) | Q(
        state=MediaStorageOperation.State.PROCESSING,
        next_attempt_at__isnull=False,
        next_attempt_at__lte=now,
    )
    queryset = MediaStorageOperation.objects.filter(due)
    if connection.features.has_select_for_update_skip_locked:
        queryset = queryset.select_for_update(skip_locked=True)
    else:
        queryset = queryset.select_for_update()
    return tuple(
        queryset.order_by(
            F("next_attempt_at").asc(nulls_first=True), "created_at", "id"
        )[:limit]
    )


def training_records_for_scope(
    *,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> QuerySet[TrainingRecord]:
    records = TrainingRecord.objects.select_related(
        "member", "course", "course__coach", "course__member", "course__venue",
    )
    if not account_is_active:
        return records.none()
    visible_courses = courses_for_scope(
        role_codes=role_codes,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    )
    records = records.filter(course_id__in=visible_courses.values("id"))
    if (
        Role.Code.MEMBER in role_codes
        and Role.Code.OWNER not in role_codes
        and Role.Code.COACH not in role_codes
    ):
        records = records.filter(member_id=member_id)
    return records.order_by(
        "-course__starts_at", "-id"
    )


def training_record_for_scope(
    *,
    record_id: int,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> TrainingRecord | None:
    return training_records_for_scope(
        role_codes=role_codes,
        account_is_active=account_is_active,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    ).filter(id=record_id).first()


def training_record_for_course_scope(
    *,
    course_id: int,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> TrainingRecord | None:
    return training_records_for_scope(
        role_codes=role_codes,
        account_is_active=account_is_active,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    ).filter(
        course_id=course_id,
        member_id=F("course__member_id"),
    ).first()


def training_record_for_course_member_scope(
    *,
    course_id: int,
    target_member_id: int,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> TrainingRecord | None:
    return training_records_for_scope(
        role_codes=role_codes,
        account_is_active=account_is_active,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    ).filter(course_id=course_id, member_id=target_member_id).first()


def media_for_record_scope(
    *,
    record_id: int,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> QuerySet[TrainingRecordMedia]:
    visible_records = training_records_for_scope(
        role_codes=role_codes,
        account_is_active=account_is_active,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    )
    return TrainingRecordMedia.objects.filter(
        record_id=record_id,
        record_id__in=visible_records.values("id"),
        storage_state=TrainingRecordMedia.StorageState.READY,
    ).order_by("sort_order", "uploaded_at", "id")


def media_item_for_record_scope(
    *,
    record_id: int,
    media_id: int,
    role_codes: Collection[str],
    account_is_active: bool,
    coach_id: int | None,
    member_id: int | None,
    coach_is_active: bool,
    member_is_active: bool,
    now: datetime,
) -> TrainingRecordMedia | None:
    return media_for_record_scope(
        record_id=record_id,
        role_codes=role_codes,
        account_is_active=account_is_active,
        coach_id=coach_id,
        member_id=member_id,
        coach_is_active=coach_is_active,
        member_is_active=member_is_active,
        now=now,
    ).filter(id=media_id).first()
