from dataclasses import replace
from datetime import datetime, timedelta, timezone as datetime_timezone
from io import BytesIO
import os
import time
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import uuid4

import pytest
from django.utils import timezone
from django.test import override_settings

from application.errors import ApplicationError, NotFoundError
from application.ports import StorageUnavailableError, TemporaryAccess
from application.queries.training import get_training_record_media, list_training_record_media
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue

pytestmark = pytest.mark.django_db


class ObservableStorage:
    def __init__(self, *, fail_on_call=None):
        self.calls = []
        self.fail_on_call = fail_on_call

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        self.calls.append((storage_key, ttl_seconds))
        if self.fail_on_call == len(self.calls):
            raise StorageUnavailableError(operation="presign")
        return TemporaryAccess(
            access_url=f"https://media.example/{storage_key}?call={len(self.calls)}",
            expires_at=datetime(2026, 8, 11, 4, len(self.calls), tzinfo=datetime_timezone.utc),
        )


@pytest.fixture(autouse=True)
def roles():
    for code in Role.Code.values: Role.objects.get_or_create(code=code)


def account(mobile, *roles):
    value = UserAccount.objects.create_user(mobile=mobile, password="Media-query-password-42")
    for code in roles: AccountRole.objects.create(account=value, role=Role.objects.get(code=code))
    return value


def facts():
    coach_account = account("13741000001", Role.Code.COACH)
    coach = Coach.objects.create(account=coach_account, name="coach")
    member_account = account("13741000002", Role.Code.MEMBER)
    member = Member.objects.create(account=member_account, name="member", current_coach=coach)
    owner = account("13741000003", Role.Code.OWNER)
    venue = Venue.objects.create(name="venue", address="address", status=Venue.Status.ACTIVE)
    start = timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=start, ends_at=start + timedelta(hours=1))
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    items = [TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key=str(i), original_filename=f"{i}.jpg", file_size=i, uploaded_by=coach_account, sort_order=order) for i, order in ((1, 5), (2, 5), (3, 1))]
    return coach_account, member_account, owner, record, items


def test_owner_coach_and_member_read_stable_order_and_dto():
    coach, member, owner, record, items = facts(); now = timezone.now()
    for actor in (owner, coach, member):
        storage = ObservableStorage()
        views = list_training_record_media(
            actor_account_id=actor.id, record_id=record.id, now=now,
            storage=storage, url_ttl_seconds=37,
        )
        assert [view.id for view in views] == [items[2].id, items[0].id, items[1].id]
        assert not hasattr(views[0], "storage_key")
        assert views[0].access_url.startswith("https://media.example/")
        assert views[0].expires_at.tzinfo == datetime_timezone.utc
        assert storage.calls == [("3", 37), ("1", 37), ("2", 37)]

        detail_storage = ObservableStorage()
        detail = get_training_record_media(
            actor_account_id=actor.id, record_id=record.id, media_id=items[0].id,
            now=now, storage=detail_storage, url_ttl_seconds=37,
        )
        assert detail.access_url.endswith("call=1")
        assert detail_storage.calls == [("1", 37)]


def test_out_of_scope_media_is_404():
    _, _, _, record, items = facts()
    outsider = account("13741000009", Role.Code.COACH); Coach.objects.create(account=outsider, name="other")
    storage = ObservableStorage()
    with pytest.raises(NotFoundError):
        get_training_record_media(
            actor_account_id=outsider.id, record_id=record.id, media_id=items[0].id,
            now=timezone.now(), storage=storage, url_ttl_seconds=37,
        )
    with pytest.raises(NotFoundError):
        list_training_record_media(
            actor_account_id=outsider.id, record_id=record.id, now=timezone.now(),
            storage=storage, url_ttl_seconds=37,
        )
    assert storage.calls == []


def test_pending_delete_is_hidden_without_presign_and_detail_is_404():
    _, _, owner, record, items = facts()
    items[0].storage_state = TrainingRecordMedia.StorageState.PENDING_DELETE
    items[0].save(update_fields=["storage_state"])
    storage = ObservableStorage()

    views = list_training_record_media(
        actor_account_id=owner.id, record_id=record.id, now=timezone.now(),
        storage=storage, url_ttl_seconds=37,
    )
    assert [item.id for item in views] == [items[2].id, items[1].id]
    assert storage.calls == [("3", 37), ("2", 37)]
    with pytest.raises(NotFoundError):
        get_training_record_media(
            actor_account_id=owner.id, record_id=record.id, media_id=items[0].id,
            now=timezone.now(), storage=storage, url_ttl_seconds=37,
        )
    assert storage.calls == [("3", 37), ("2", 37)]


def test_list_presign_failure_is_one_stable_error_not_a_partial_result():
    _, _, owner, record, _ = facts()
    storage = ObservableStorage(fail_on_call=2)

    with pytest.raises(ApplicationError) as caught:
        list_training_record_media(
            actor_account_id=owner.id, record_id=record.id, now=timezone.now(),
            storage=storage, url_ttl_seconds=37,
        )
    assert caught.value.code == "media_storage_unavailable"
    assert caught.value.details == {}
    assert storage.calls == [("3", 37), ("1", 37)]
    assert "media.example" not in str(caught.value)


def test_repeated_query_signs_fresh_urls_without_persisting_them():
    _, _, owner, record, items = facts()
    storage = ObservableStorage()
    first = get_training_record_media(
        actor_account_id=owner.id, record_id=record.id, media_id=items[0].id,
        now=timezone.now(), storage=storage, url_ttl_seconds=37,
    )
    second = get_training_record_media(
        actor_account_id=owner.id, record_id=record.id, media_id=items[0].id,
        now=timezone.now(), storage=storage, url_ttl_seconds=37,
    )
    assert first.access_url != second.access_url
    items[0].refresh_from_db()
    assert items[0].storage_key == "1"


def test_configured_ttl_is_used_and_non_utc_expiry_is_normalized():
    _, _, owner, record, items = facts()

    class OffsetStorage(ObservableStorage):
        def temporary_get_url(self, *, storage_key, ttl_seconds):
            self.calls.append((storage_key, ttl_seconds))
            return TemporaryAccess(
                access_url="https://media.example/signed",
                expires_at=datetime.fromisoformat("2026-08-11T12:00:00+08:00"),
            )

    storage = OffsetStorage()
    with override_settings(MEDIA_STORAGE=type("Config", (), {"get_url_ttl_seconds": 19})()):
        view = get_training_record_media(
            actor_account_id=owner.id, record_id=record.id, media_id=items[0].id,
            now=timezone.now(), storage=storage,
        )
    assert storage.calls == [("1", 19)]
    assert view.expires_at.isoformat() == "2026-08-11T04:00:00+00:00"


def test_cross_record_media_id_is_hidden_before_storage_call():
    coach, _, owner, record, _ = facts()
    other_course = Course.objects.create(
        coach=record.course.coach, member=record.course.member, venue=record.course.venue,
        starts_at=record.course.starts_at - timedelta(hours=2),
        ends_at=record.course.starts_at - timedelta(hours=1),
    )
    other_record = TrainingRecord.objects.create(course=other_course, action_teaching="other")
    other_item = TrainingRecordMedia.objects.create(
        record=other_record, media_type="image", storage_key="other",
        original_filename="other.jpg", file_size=1, uploaded_by=coach,
    )
    storage = ObservableStorage()
    with pytest.raises(NotFoundError):
        get_training_record_media(
            actor_account_id=owner.id, record_id=record.id, media_id=other_item.id,
            now=timezone.now(), storage=storage, url_ttl_seconds=37,
        )
    assert other_record.id != record.id
    assert storage.calls == []


def test_owner_coach_union_and_disabled_historical_profiles_keep_read_scope():
    coach_account, member_account, owner, record, items = facts()
    owner_coach = account("13741000008", Role.Code.OWNER, Role.Code.COACH)
    Coach.objects.create(account=owner_coach, name="owner coach")
    record.course.coach.status = Coach.Status.DISABLED
    record.course.coach.save(update_fields=["status"])
    record.course.member.status = Member.Status.DISABLED
    record.course.member.save(update_fields=["status"])

    for actor in (owner_coach, coach_account, member_account):
        storage = ObservableStorage()
        views = list_training_record_media(
            actor_account_id=actor.id, record_id=record.id, now=timezone.now(),
            storage=storage, url_ttl_seconds=37,
        )
        assert [item.id for item in views] == [items[2].id, items[0].id, items[1].id]
        assert len(storage.calls) == 3


class CountingStorage:
    def __init__(self, delegate):
        self.delegate = delegate
        self.calls = []

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        self.calls.append((storage_key, ttl_seconds))
        return self.delegate.temporary_get_url(
            storage_key=storage_key, ttl_seconds=ttl_seconds
        )


@pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in")
def test_real_minio_urls_work_for_three_roles_expire_and_outsider_never_signs():
    from config.media_storage import load_media_storage_config
    from infrastructure.storage.s3 import S3FileStorage

    coach, member, owner, record, items = facts()
    config = load_media_storage_config(os.environ)
    adapter = S3FileStorage(config)
    keys = [f"training-records/{record.id}/{uuid4().hex}" for _ in items[:2]]
    payloads = [b"\xff\xd8\xff\xd9", b"\x00\x00\x00\x18ftypmp42"]
    TrainingRecordMedia.objects.filter(id=items[0].id).update(storage_key=keys[0])
    TrainingRecordMedia.objects.filter(id=items[1].id).update(storage_key=keys[1])
    items[2].storage_state = TrainingRecordMedia.StorageState.PENDING_DELETE
    items[2].save(update_fields=["storage_state"])
    try:
        for key, payload, content_type in zip(
            keys, payloads, ("image/jpeg", "video/mp4"), strict=True
        ):
            adapter.put(
                storage_key=key, stream=BytesIO(payload), size=len(payload),
                content_type=content_type,
            )
        latest_url = None
        for actor in (owner, coach, member):
            storage = CountingStorage(adapter)
            views = list_training_record_media(
                actor_account_id=actor.id, record_id=record.id, now=timezone.now(),
                storage=storage, url_ttl_seconds=1,
            )
            assert [item.id for item in views] == [items[0].id, items[1].id]
            assert storage.calls == [(keys[0], 1), (keys[1], 1)]
            for view, payload in zip(views, payloads, strict=True):
                with urlopen(view.access_url, timeout=5) as response:
                    assert response.read() == payload
            latest_url = views[0].access_url

        outsider = account("13741000009", Role.Code.COACH)
        Coach.objects.create(account=outsider, name="other")
        outsider_storage = CountingStorage(adapter)
        with pytest.raises(NotFoundError):
            list_training_record_media(
                actor_account_id=outsider.id, record_id=record.id, now=timezone.now(),
                storage=outsider_storage, url_ttl_seconds=1,
            )
        assert outsider_storage.calls == []

        time.sleep(2)
        with pytest.raises(HTTPError) as expired:
            urlopen(latest_url, timeout=5)
        assert expired.value.code in {400, 403}
    finally:
        for key in keys:
            adapter.delete(storage_key=key)


@pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in")
def test_real_minio_missing_bucket_or_key_fails_media_list_and_detail_as_a_whole():
    from config.media_storage import load_media_storage_config
    from infrastructure.storage.s3 import S3FileStorage

    coach, _, _, record, items = facts()
    config = load_media_storage_config(os.environ)
    good = S3FileStorage(config)
    key = f"training-records/{record.id}/{uuid4().hex}"
    good.put(
        storage_key=key,
        stream=BytesIO(b"query-readiness"),
        size=len(b"query-readiness"),
        content_type="image/jpeg",
    )
    TrainingRecordMedia.objects.filter(
        record=record,
        storage_state=TrainingRecordMedia.StorageState.READY,
    ).update(storage_key=key)
    try:
        missing_bucket = S3FileStorage(
            replace(config, bucket="missing-stage7-query-9876543210123")
        )
        for query in (
            lambda: list_training_record_media(
                actor_account_id=coach.id,
                record_id=record.id,
                now=timezone.now(),
                storage=missing_bucket,
                url_ttl_seconds=60,
            ),
            lambda: get_training_record_media(
                actor_account_id=coach.id,
                record_id=record.id,
                media_id=items[0].id,
                now=timezone.now(),
                storage=missing_bucket,
                url_ttl_seconds=60,
            ),
        ):
            with pytest.raises(ApplicationError) as caught:
                query()
            assert caught.value.code == "media_storage_unavailable"

        TrainingRecordMedia.objects.filter(id=items[0].id).update(
            storage_key=f"training-records/{record.id}/{uuid4().hex}"
        )
        with pytest.raises(ApplicationError) as missing:
            get_training_record_media(
                actor_account_id=coach.id,
                record_id=record.id,
                media_id=items[0].id,
                now=timezone.now(),
                storage=good,
                url_ttl_seconds=60,
            )
        assert missing.value.code == "media_storage_unavailable"
    finally:
        good.delete(storage_key=key)
