from dataclasses import replace
from datetime import timedelta, timezone as datetime_timezone
from io import BytesIO
import os
from uuid import uuid4

import pytest
from django.utils import timezone

from application.errors import ApplicationError, NotFoundError, PermissionDenied
from application.ports import StorageUnavailableError, TemporaryAccess
from application.queries.training import (
    get_training_record,
    get_training_record_for_course,
    list_training_records,
)
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


class Storage:
    def __init__(self, *, fail_on_call=None):
        self.calls = []
        self.fail_on_call = fail_on_call
    def temporary_get_url(self, *, storage_key, ttl_seconds):
        self.calls.append((storage_key, ttl_seconds))
        if self.fail_on_call == len(self.calls):
            raise StorageUnavailableError(operation="presign")
        return TemporaryAccess(
            access_url=f"https://media.example/{storage_key}",
            expires_at=timezone.now().astimezone(datetime_timezone(timedelta(hours=8))),
        )


@pytest.fixture(autouse=True)
def fixed_roles():
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        Role.objects.get_or_create(code=code)


def account(mobile, *roles, status=UserAccount.Status.ACTIVE):
    result = UserAccount.objects.create_user(
        mobile=mobile,
        password="Training-query-password-42",
        status=status,
    )
    for code in roles:
        AccountRole.objects.create(account=result, role=Role.objects.get(code=code))
    return result


def record_parts(prefix, *, starts_at, coach_status=Coach.Status.ACTIVE,
                 member_status=Member.Status.ACTIVE, cancelled=False):
    coach_account = account(f"138391{prefix:05d}", Role.Code.COACH)
    member_account = account(f"138392{prefix:05d}", Role.Code.MEMBER)
    coach = Coach.objects.create(account=coach_account, name=f"教练-{prefix}", status=coach_status)
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name=f"会员-{prefix}",
        status=member_status,
    )
    venue = Venue.objects.create(name=f"场馆-{prefix}", address="地址", status="active")
    values = {
        "coach": coach,
        "member": member,
        "venue": venue,
        "starts_at": starts_at,
        "ends_at": starts_at + timedelta(hours=1),
    }
    if cancelled:
        owner = account(f"138393{prefix:05d}", Role.Code.OWNER)
        values.update(
            schedule_status=Course.ScheduleStatus.CANCELLED,
            cancelled_at=timezone.now(),
            cancelled_by=owner,
        )
    course = Course.objects.create(**values)
    record = TrainingRecord.objects.create(course=course, action_teaching=f"动作-{prefix}")
    return coach_account, member_account, coach, member, record


def media(record, uploader, key, *, order, state=TrainingRecordMedia.StorageState.READY):
    return TrainingRecordMedia.objects.create(
        record=record, media_type="image", storage_key=key,
        original_filename=f"{key}.jpg", file_size=1, uploaded_by=uploader,
        sort_order=order, storage_state=state,
    )


def test_owner_receives_explicit_record_dto_with_ordered_media_metadata():
    now = timezone.now()
    coach_account, _, _, _, record = record_parts(1, starts_at=now - timedelta(hours=2))
    owner = account("13839900001", Role.Code.OWNER)
    later = TrainingRecordMedia.objects.create(
        record=record, media_type="video", storage_key="later", original_filename="later.mp4",
        file_size=2, uploaded_by=coach_account, sort_order=1,
    )
    earlier = TrainingRecordMedia.objects.create(
        record=record, media_type="image", storage_key="earlier", original_filename="earlier.jpg",
        file_size=1, uploaded_by=coach_account, sort_order=1,
    )
    TrainingRecordMedia.objects.filter(id=earlier.id).update(uploaded_at=later.uploaded_at - timedelta(seconds=1))

    storage = Storage()
    view = get_training_record(
        actor_account_id=owner.id, record_id=record.id, now=now,
        storage=storage, url_ttl_seconds=41,
    )

    assert view.course_id == record.course_id
    assert view.coach_id == record.course.coach_id
    assert view.member_id == record.course.member_id
    assert view.venue_id == record.course.venue_id
    assert view.display_status == "finished"
    assert [item.id for item in view.media] == [earlier.id, later.id]
    assert view.media[0].access_url == "https://media.example/earlier"
    assert not hasattr(view.media[0], "storage_key")
    assert storage.calls == [("earlier", 41), ("later", 41)]

    earlier.storage_state = TrainingRecordMedia.StorageState.PENDING_DELETE
    earlier.save(update_fields=["storage_state"])
    hidden = get_training_record(
        actor_account_id=owner.id, record_id=record.id, now=now,
        storage=Storage(), url_ttl_seconds=41,
    )
    assert [item.id for item in hidden.media] == [later.id]


def test_coach_and_member_only_list_records_from_their_courses():
    now = timezone.now()
    coach_account, member_account, _, _, own = record_parts(2, starts_at=now - timedelta(hours=2))
    _, _, _, _, other = record_parts(3, starts_at=now - timedelta(hours=2))

    assert [item.id for item in list_training_records(actor_account_id=coach_account.id, now=now)] == [own.id]
    assert [item.id for item in list_training_records(actor_account_id=member_account.id, now=now)] == [own.id]
    assert other.id not in {item.id for item in list_training_records(actor_account_id=coach_account.id, now=now)}


def test_owner_coach_role_union_can_read_others_but_not_write_contract_is_unchanged():
    now = timezone.now()
    actor = account("13839900004", Role.Code.OWNER, Role.Code.COACH)
    Coach.objects.create(account=actor, name="老板教练")
    _, _, _, _, other = record_parts(4, starts_at=now - timedelta(hours=2))

    assert [item.id for item in list_training_records(actor_account_id=actor.id, now=now)] == [other.id]


def test_disabled_profiles_only_keep_finished_or_cancelled_history():
    now = timezone.now()
    coach_account, member_account, coach, member, finished = record_parts(
        5,
        starts_at=now - timedelta(hours=2),
        coach_status=Coach.Status.DISABLED,
        member_status=Member.Status.DISABLED,
    )
    venue = Venue.objects.create(name="未来场馆", address="地址", status="active")
    future_course = Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3),
    )
    future = TrainingRecord.objects.create(course=future_course, action_teaching="未来非法持久化反例")
    cancelled_by = account("13839900005", Role.Code.OWNER)
    cancelled_course = Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=now + timedelta(hours=4), ends_at=now + timedelta(hours=5),
        schedule_status=Course.ScheduleStatus.CANCELLED,
        cancelled_at=now,
        cancelled_by=cancelled_by,
    )
    cancelled = TrainingRecord.objects.create(
        course=cancelled_course, action_teaching="取消历史"
    )

    coach_ids = [item.id for item in list_training_records(actor_account_id=coach_account.id, now=now)]
    member_ids = [item.id for item in list_training_records(actor_account_id=member_account.id, now=now)]
    assert coach_ids == member_ids == [cancelled.id, finished.id]
    assert future.id not in coach_ids


def test_out_of_scope_detail_is_hidden_and_disabled_account_is_denied():
    now = timezone.now()
    actor, _, _, _, own = record_parts(6, starts_at=now - timedelta(hours=2))
    _, _, _, _, other = record_parts(7, starts_at=now - timedelta(hours=2))

    with pytest.raises(NotFoundError) as hidden:
        get_training_record(actor_account_id=actor.id, record_id=other.id, now=now)
    assert hidden.value.code == "resource_not_found"

    actor.status = UserAccount.Status.DISABLED
    actor.save(update_fields=["status"])
    with pytest.raises(PermissionDenied) as disabled:
        get_training_record(actor_account_id=actor.id, record_id=own.id, now=now)
    assert disabled.value.code == "permission_denied"


def test_course_singleton_query_returns_scoped_record_and_unifies_hidden_or_absent_as_404():
    now = timezone.now()
    actor, _, _, _, own = record_parts(8, starts_at=now - timedelta(hours=2))
    _, _, _, _, other = record_parts(9, starts_at=now - timedelta(hours=2))

    view = get_training_record_for_course(
        actor_account_id=actor.id, course_id=own.course_id, now=now
    )
    assert (view.id, view.course_id) == (own.id, own.course_id)

    for course_id in (other.course_id, 999999):
        with pytest.raises(NotFoundError) as hidden:
            get_training_record_for_course(
                actor_account_id=actor.id, course_id=course_id, now=now
            )
        assert hidden.value.code == "resource_not_found"


def test_record_list_signs_every_embedded_ready_media_in_record_and_media_order():
    now = timezone.now()
    newest_actor, _, _, _, newest = record_parts(10, starts_at=now - timedelta(hours=1))
    older_actor, _, _, _, older = record_parts(11, starts_at=now - timedelta(hours=3))
    owner = account("13839900010", Role.Code.OWNER)
    media(newest, newest_actor, "new-second", order=2)
    media(newest, newest_actor, "new-first", order=1)
    media(newest, newest_actor, "new-hidden", order=0, state=TrainingRecordMedia.StorageState.PENDING_DELETE)
    media(older, older_actor, "old-only", order=1)
    storage = Storage()

    records = list_training_records(
        actor_account_id=owner.id, now=now, storage=storage, url_ttl_seconds=53,
    )

    assert [record.id for record in records] == [newest.id, older.id]
    assert [[item.access_url for item in record.media] for record in records] == [
        ["https://media.example/new-first", "https://media.example/new-second"],
        ["https://media.example/old-only"],
    ]
    assert all(
        item.expires_at.utcoffset() == timedelta(0) and not hasattr(item, "storage_key")
        for record in records for item in record.media
    )
    assert storage.calls == [
        ("new-first", 53), ("new-second", 53), ("old-only", 53),
    ]


def test_record_list_late_presign_failure_returns_no_partial_records_or_media():
    now = timezone.now()
    first_actor, _, _, _, first = record_parts(12, starts_at=now - timedelta(hours=1))
    second_actor, _, _, _, second = record_parts(13, starts_at=now - timedelta(hours=3))
    owner = account("13839900011", Role.Code.OWNER)
    media(first, first_actor, "first-a", order=1)
    media(first, first_actor, "first-b", order=2)
    media(second, second_actor, "late-failure", order=1)
    storage = Storage(fail_on_call=3)
    result = "no-partial-result"

    with pytest.raises(ApplicationError) as caught:
        result = list_training_records(
            actor_account_id=owner.id, now=now, storage=storage, url_ttl_seconds=59,
        )

    assert result == "no-partial-result"
    assert caught.value.code == "media_storage_unavailable"
    assert storage.calls == [("first-a", 59), ("first-b", 59), ("late-failure", 59)]


def test_course_singleton_signs_all_ready_media_and_hidden_scope_calls_nothing():
    now = timezone.now()
    actor, _, _, _, own = record_parts(14, starts_at=now - timedelta(hours=2))
    other_actor, _, _, _, other = record_parts(15, starts_at=now - timedelta(hours=2))
    media(own, actor, "singleton-second", order=2)
    media(own, actor, "singleton-first", order=1)
    media(own, actor, "singleton-hidden", order=0, state=TrainingRecordMedia.StorageState.PENDING_DELETE)
    media(other, other_actor, "out-of-scope", order=1)
    storage = Storage()

    view = get_training_record_for_course(
        actor_account_id=actor.id, course_id=own.course_id, now=now,
        storage=storage, url_ttl_seconds=61,
    )
    assert [item.access_url for item in view.media] == [
        "https://media.example/singleton-first",
        "https://media.example/singleton-second",
    ]
    assert all(item.expires_at.utcoffset() == timedelta(0) for item in view.media)
    assert all(not hasattr(item, "storage_key") for item in view.media)
    assert storage.calls == [("singleton-first", 61), ("singleton-second", 61)]

    hidden_storage = Storage()
    with pytest.raises(NotFoundError):
        get_training_record_for_course(
            actor_account_id=actor.id, course_id=other.course_id, now=now,
            storage=hidden_storage, url_ttl_seconds=61,
        )
    assert hidden_storage.calls == []


def test_course_singleton_late_presign_failure_returns_no_partial_media():
    now = timezone.now()
    actor, _, _, _, record = record_parts(16, starts_at=now - timedelta(hours=2))
    media(record, actor, "singleton-ok", order=1)
    media(record, actor, "singleton-fails", order=2)
    storage = Storage(fail_on_call=2)
    result = "no-partial-result"

    with pytest.raises(ApplicationError) as caught:
        result = get_training_record_for_course(
            actor_account_id=actor.id, course_id=record.course_id, now=now,
            storage=storage, url_ttl_seconds=67,
        )
    assert result == "no-partial-result"
    assert caught.value.code == "media_storage_unavailable"
    assert storage.calls == [("singleton-ok", 67), ("singleton-fails", 67)]


@pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in")
def test_real_minio_missing_bucket_fails_record_list_and_singleton_without_partial_dto():
    from config.media_storage import load_media_storage_config
    from infrastructure.storage.s3 import S3FileStorage

    now = timezone.now()
    actor, _, _, _, record = record_parts(17, starts_at=now - timedelta(hours=2))
    config = load_media_storage_config(os.environ)
    good = S3FileStorage(config)
    key = f"training-records/{record.id}/{uuid4().hex}"
    good.put(
        storage_key=key,
        stream=BytesIO(b"embedded-readiness"),
        size=len(b"embedded-readiness"),
        content_type="image/jpeg",
    )
    media(record, actor, key, order=1)
    missing_bucket = S3FileStorage(
        replace(config, bucket="missing-stage7-record-9876543210123")
    )
    try:
        result = "no-partial-result"
        with pytest.raises(ApplicationError) as listed:
            result = list_training_records(
                actor_account_id=actor.id,
                now=now,
                storage=missing_bucket,
                url_ttl_seconds=60,
            )
        assert result == "no-partial-result"
        assert listed.value.code == "media_storage_unavailable"

        result = "no-partial-result"
        with pytest.raises(ApplicationError) as singleton:
            result = get_training_record_for_course(
                actor_account_id=actor.id,
                course_id=record.course_id,
                now=now,
                storage=missing_bucket,
                url_ttl_seconds=60,
            )
        assert result == "no-partial-result"
        assert singleton.value.code == "media_storage_unavailable"
    finally:
        good.delete(storage_key=key)
