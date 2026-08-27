from datetime import datetime, timedelta, timezone

import pytest
from django.db import transaction

from apps.accounts.models import UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.training.selectors import (
    has_training_record,
    locked_training_record_media,
    locked_training_records,
    media_for_record_scope,
    media_item_for_record_scope,
    training_record_for_course,
    training_record_for_course_scope,
    training_record_for_scope,
    training_records_for_scope,
)
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db
UTC = timezone.utc
NOW = datetime(2026, 8, 11, 8, tzinfo=UTC)


def make_course(
    suffix: str,
    *,
    starts_at: datetime = NOW - timedelta(hours=2),
    cancelled: bool = False,
) -> tuple[Course, Coach, Member]:
    coach = Coach.objects.create(name=f"教练-{suffix}")
    member = Member.objects.create(name=f"会员-{suffix}", current_coach=coach)
    venue = Venue.objects.create(name=f"场馆-{suffix}", address="地址", status="active")
    values = {
        "coach": coach,
        "member": member,
        "venue": venue,
        "starts_at": starts_at,
        "ends_at": starts_at + timedelta(hours=1),
    }
    if cancelled:
        actor = UserAccount.objects.create_user(
            mobile=f"138{UserAccount.objects.count():08d}"
        )
        values.update(
            schedule_status=Course.ScheduleStatus.CANCELLED,
            cancelled_at=NOW,
            cancelled_by=actor,
        )
    return Course.objects.create(**values), coach, member


def make_record(suffix: str, **course_kwargs) -> tuple[TrainingRecord, Coach, Member]:
    course, coach, member = make_course(suffix, **course_kwargs)
    record = TrainingRecord.objects.create(course=course, action_teaching="动作教学")
    return record, coach, member


def make_uploader() -> UserAccount:
    return UserAccount.objects.create_user(
        mobile=f"137{UserAccount.objects.count():08d}"
    )


def make_media(
    record: TrainingRecord,
    uploader: UserAccount,
    suffix: str,
    *,
    sort_order: int,
) -> TrainingRecordMedia:
    return TrainingRecordMedia.objects.create(
        record=record,
        media_type=TrainingRecordMedia.MediaType.IMAGE,
        storage_key=f"records/{record.id}/{suffix}.jpg",
        original_filename=f"{suffix}.jpg",
        file_size=1,
        uploaded_by=uploader,
        sort_order=sort_order,
    )


def scope_values(
    *,
    role_codes,
    coach_id=None,
    member_id=None,
    account_is_active=True,
    coach_is_active=True,
    member_is_active=True,
):
    return {
        "role_codes": role_codes,
        "account_is_active": account_is_active,
        "coach_id": coach_id,
        "member_id": member_id,
        "coach_is_active": coach_is_active,
        "member_is_active": member_is_active,
        "now": NOW,
    }


def test_course_record_lookup_distinguishes_absence_and_presence() -> None:
    course, _, _ = make_course("单例")
    assert training_record_for_course(course_id=course.id) is None
    assert not has_training_record(course_id=course.id)

    record = TrainingRecord.objects.create(course=course, action_teaching="动作")
    assert training_record_for_course(course_id=course.id) == record
    assert has_training_record(course_id=course.id)


def test_lock_selectors_deduplicate_order_and_immediately_materialize() -> None:
    first, _, _ = make_record("甲")
    second, _, _ = make_record("乙")
    uploader = make_uploader()
    first_media = make_media(first, uploader, "甲", sort_order=2)
    second_media = make_media(second, uploader, "乙", sort_order=1)

    with transaction.atomic():
        records = locked_training_records(
            record_ids=[second.id, first.id, second.id]
        )
        media = locked_training_record_media(
            media_ids=[second_media.id, first_media.id, second_media.id]
        )

    assert isinstance(records, tuple)
    assert isinstance(media, tuple)
    assert [item.id for item in records] == [first.id, second.id]
    assert [item.id for item in media] == [first_media.id, second_media.id]


def test_owner_scope_sees_all_but_disabled_account_sees_nothing() -> None:
    first, _, _ = make_record("老板甲")
    second, _, _ = make_record("老板乙", starts_at=NOW)

    visible = training_records_for_scope(**scope_values(role_codes={"owner"}))
    assert list(visible.values_list("id", flat=True)) == [second.id, first.id]
    assert not training_records_for_scope(
        **scope_values(role_codes={"owner"}, account_is_active=False)
    ).exists()


@pytest.mark.parametrize("role", ["coach", "member"])
def test_active_coach_and_member_scope_share_list_detail_and_hide_other_ids(role) -> None:
    own, coach, member = make_record(f"{role}-本人")
    hidden, _, _ = make_record(f"{role}-他人", starts_at=NOW)
    values = scope_values(
        role_codes={role},
        coach_id=coach.id if role == "coach" else None,
        member_id=member.id if role == "member" else None,
    )

    assert list(training_records_for_scope(**values)) == [own]
    assert training_record_for_scope(record_id=own.id, **values) == own
    assert training_record_for_scope(record_id=hidden.id, **values) is None
    assert training_record_for_course_scope(course_id=own.course_id, **values) == own
    assert training_record_for_course_scope(course_id=hidden.course_id, **values) is None


@pytest.mark.parametrize("role", ["coach", "member"])
def test_disabled_profile_scope_only_keeps_finished_and_cancelled_history(role) -> None:
    finished, coach, member = make_record(
        f"{role}-结束", starts_at=NOW - timedelta(hours=2)
    )
    in_progress, _, _ = make_record(
        f"{role}-进行", starts_at=NOW - timedelta(minutes=30)
    )
    future, _, _ = make_record(f"{role}-未来", starts_at=NOW + timedelta(hours=1))
    cancelled, _, _ = make_record(
        f"{role}-取消", starts_at=NOW + timedelta(hours=2), cancelled=True
    )

    relation_field = "coach" if role == "coach" else "member"
    relation_value = coach if role == "coach" else member
    Course.objects.filter(
        id__in=[in_progress.course_id, future.course_id, cancelled.course_id]
    ).update(**{relation_field: relation_value})
    if role == "member":
        TrainingRecord.objects.filter(
            id__in=[in_progress.id, future.id, cancelled.id]
        ).update(member=member)
    values = scope_values(
        role_codes={role},
        coach_id=coach.id if role == "coach" else None,
        member_id=member.id if role == "member" else None,
        coach_is_active=role != "coach",
        member_is_active=role != "member",
    )

    ids = set(training_records_for_scope(**values).values_list("id", flat=True))
    assert ids == {finished.id, cancelled.id}
    assert in_progress.id not in ids
    assert future.id not in ids


def test_owner_plus_coach_scope_is_role_union() -> None:
    own, coach, _ = make_record("并集本人")
    other, _, _ = make_record("并集他人", starts_at=NOW)
    values = scope_values(
        role_codes={"owner", "coach"},
        coach_id=coach.id,
        coach_is_active=False,
    )
    assert list(training_records_for_scope(**values)) == [other, own]


def test_active_course_coach_keeps_all_lifecycle_records_after_member_reassignment() -> None:
    finished, coach, original_member = make_record(
        "原教练结束", starts_at=NOW - timedelta(hours=2)
    )
    in_progress, _, _ = make_record(
        "原教练进行", starts_at=NOW - timedelta(minutes=30)
    )
    future, _, _ = make_record("原教练未来", starts_at=NOW + timedelta(hours=1))
    cancelled, _, _ = make_record(
        "原教练取消", starts_at=NOW + timedelta(hours=2), cancelled=True
    )
    Course.objects.filter(
        id__in=[in_progress.course_id, future.course_id, cancelled.course_id]
    ).update(coach=coach, member=original_member)
    replacement = Coach.objects.create(name="新当前教练")
    original_member.current_coach = replacement
    original_member.save(update_fields=["current_coach", "updated_at"])

    ids = set(
        training_records_for_scope(
            **scope_values(role_codes={"coach"}, coach_id=coach.id)
        ).values_list("id", flat=True)
    )
    assert ids == {finished.id, in_progress.id, future.id, cancelled.id}


def test_media_scope_reuses_record_scope_and_constrains_detail_to_record() -> None:
    own, coach, _ = make_record("媒体本人")
    other, _, _ = make_record("媒体他人", starts_at=NOW)
    uploader = make_uploader()
    own_media = make_media(own, uploader, "own", sort_order=0)
    hidden_media = make_media(other, uploader, "hidden", sort_order=0)
    values = scope_values(role_codes={"coach"}, coach_id=coach.id)

    assert list(media_for_record_scope(record_id=own.id, **values)) == [own_media]
    assert not media_for_record_scope(record_id=other.id, **values).exists()
    assert media_item_for_record_scope(
        record_id=own.id, media_id=own_media.id, **values
    ) == own_media
    assert media_item_for_record_scope(
        record_id=own.id, media_id=hidden_media.id, **values
    ) is None
    assert media_item_for_record_scope(
        record_id=other.id, media_id=hidden_media.id, **values
    ) is None


def test_media_order_uses_sort_uploaded_at_and_id_as_stable_keys() -> None:
    record, _, member = make_record("媒体排序")
    uploader = make_uploader()
    later_order = make_media(record, uploader, "later-order", sort_order=2)
    first = make_media(record, uploader, "first", sort_order=1)
    second = make_media(record, uploader, "second", sort_order=1)
    shared_time = NOW - timedelta(days=1)
    TrainingRecordMedia.objects.filter(id__in=[first.id, second.id]).update(
        uploaded_at=shared_time
    )
    values = scope_values(role_codes={"member"}, member_id=member.id)

    assert list(media_for_record_scope(record_id=record.id, **values)) == [
        first,
        second,
        later_order,
    ]
