import base64
from dataclasses import replace
from datetime import datetime, timedelta, timezone as datetime_timezone
import json
import os
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import signing
from django.db import connection
from django.utils import timezone
from django.test import override_settings
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue
from application.ports import StorageUnavailableError, TemporaryAccess
from application.errors import ConflictError
from interfaces.api.training.media_upload import (
    LimitedMediaUploadHandler,
    MediaFileTooLarge,
)


pytestmark = pytest.mark.django_db


MINIMAL_JPEG = (
    b"\xff\xd8"
    b"\xff\xdb\x00\x43\x00" + b"\x01" * 64
    + b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
    + b"\xff\xc4\x00\x14\x00\x01" + b"\x00" * 15 + b"\x00"
    + b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x01\xff\xd9"
)
MINIMAL_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00isommp42"
MINIMAL_QUICKTIME = b"\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  "
MINIMAL_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)
MINIMAL_WEBP = b"RIFF\x12\x00\x00\x00WEBPVP8L\x05\x00\x00\x00/\x00\x00\x00\x00\x00"


class ObservableStorage:
    def __init__(self):
        self.objects = {}; self.deleted = []; self.presigned = []
        self.fail_put = self.fail_delete = self.fail_presign = False
    def put(self, *, storage_key, stream, size, content_type):
        if self.fail_put: raise StorageUnavailableError(operation="put")
        self.objects[storage_key] = (stream.read(), size, content_type)
    def delete(self, *, storage_key):
        if self.fail_delete: raise StorageUnavailableError(operation="delete")
        self.deleted.append(storage_key); self.objects.pop(storage_key, None)
    def temporary_get_url(self, *, storage_key, ttl_seconds):
        if self.fail_presign: raise StorageUnavailableError(operation="presign")
        self.presigned.append((storage_key, ttl_seconds))
        return TemporaryAccess(
            access_url=f"https://media.example/{storage_key}?signed=1",
            expires_at=datetime(2026, 8, 11, 4, 5, tzinfo=datetime_timezone.utc),
        )


@pytest.fixture(autouse=True)
def storage_boundary(monkeypatch):
    storage = ObservableStorage()
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: storage)
    return storage


@pytest.fixture(autouse=True)
def roles():
    for code in Role.Code.values:
        Role.objects.get_or_create(code=code)


def account(mobile, *role_codes, status=UserAccount.Status.ACTIVE):
    user = UserAccount.objects.create_user(mobile=mobile, password="Media-api-password-42", status=status)
    for code in role_codes:
        AccountRole.objects.create(account=user, role=Role.objects.get(code=code))
    return user


def context(prefix=1):
    coach_user = account(f"136420{prefix:05d}", Role.Code.COACH)
    member_user = account(f"136421{prefix:05d}", Role.Code.MEMBER)
    coach = Coach.objects.create(account=coach_user, name=f"coach-{prefix}")
    member = Member.objects.create(account=member_user, name=f"member-{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"venue-{prefix}", address="address", status=Venue.Status.ACTIVE)
    start = timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=start, ends_at=start + timedelta(hours=1))
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    return coach_user, member_user, course, record


def client(user=None, *, csrf=False):
    result = APIClient(enforce_csrf_checks=csrf)
    if user:
        result.force_login(user)
    return result


def media(actor, record, *, key, order=0):
    return TrainingRecordMedia.objects.create(
        record=record, media_type="image", storage_key=key,
        original_filename="photo.jpg", file_size=12,
        uploaded_by=actor, sort_order=order,
    )


def signed_cursor(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")
    payload = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return signing.Signer(
        key=settings.SECRET_KEY,
        salt="interfaces.api.training.training-record-media-cursor.v1",
    ).sign(payload)


def test_media_read_routes_scope_cross_record_and_string_ids():
    coach, member, _, record = context(1)
    item = media(coach, record, key="private/internal/key")
    for actor in (coach, member):
        detail = client(actor).get(f"/api/v1/training-records/{record.id}/media/{item.id}")
        assert detail.status_code == 200
        assert detail.json()["data"]["id"] == str(item.id)
    other, _, _, other_record = context(2)
    assert client(other).get(f"/api/v1/training-records/{record.id}/media/{item.id}").status_code == 404
    assert client(coach).get(f"/api/v1/training-records/{other_record.id}/media/{item.id}").status_code == 404


def test_record_list_detail_and_course_singleton_embed_only_signed_media_or_fail_whole(
    storage_boundary,
):
    coach, _, course, record = context(10)
    item = media(coach, record, key="training-records/10/" + "b" * 32)
    endpoints = (
        "/api/v1/training-records",
        f"/api/v1/training-records/{record.id}",
        f"/api/v1/courses/{course.id}/training-record",
    )
    for endpoint in endpoints:
        response = client(coach).get(endpoint)
        assert response.status_code == 200
        record_data = response.json()["data"]
        if isinstance(record_data, list):
            record_data = next(row for row in record_data if row["id"] == str(record.id))
        assert len(record_data["media"]) == 1
        embedded = record_data["media"][0]
        assert embedded["id"] == str(item.id)
        assert embedded["access_url"].startswith("https://media.example/")
        assert embedded["expires_at"].endswith("Z")
        assert "storage_key" not in embedded

    storage_boundary.fail_presign = True
    for endpoint in endpoints:
        response = client(coach).get(endpoint)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "media_storage_unavailable"
        assert "data" not in response.json()


def test_upload_is_multipart_only_real_and_scope_first():
    coach, _, _, record = context(3)
    outsider, _, _, _ = context(4)
    url = f"/api/v1/training-records/{record.id}/media"
    assert client(outsider).post(url, {"storage_key": "bad"}, format="multipart").status_code == 404
    assert client(coach).post(url, {"file": "not-file"}, format="json").status_code == 415
    response = client(coach).post(url, {"file": SimpleUploadedFile("a.jpg", MINIMAL_JPEG, content_type="image/jpeg")}, format="multipart")
    assert response.status_code == 201
    assert set(response.json()["data"]) == {"id", "media_type", "access_url", "expires_at", "original_filename", "file_size", "uploaded_by_id", "uploaded_at", "updated_at", "sort_order"}
    assert "storage_key" not in response.json()["data"]
    assert record.media_items.count() == 1


def test_delete_real_returns_204_and_csrf_applies():
    coach, _, _, record = context(5)
    item = media(coach, record, key="must/remain")
    url = f"/api/v1/training-records/{record.id}/media/{item.id}"
    assert client(coach, csrf=True).delete(url).status_code == 403
    response = client(coach).delete(url)
    assert response.status_code == 204
    assert not TrainingRecordMedia.objects.filter(id=item.id).exists()


def test_owner_and_member_cannot_write_media():
    coach, member_user, _, record = context(6)
    owner = account("13642999996", Role.Code.OWNER)
    item = media(coach, record, key="key")
    for actor in (owner, member_user):
        assert client(actor).put(f"/api/v1/training-records/{record.id}/media-order",
                                 {"media_ids": [item.id]}, format="json").status_code == 403
        assert client(actor).delete(f"/api/v1/training-records/{record.id}/media/{item.id}").status_code == 403


def test_upload_preflight_freezes_scope_permission_and_lifecycle_before_503():
    coach, member_user, course, record = context(8)
    url = f"/api/v1/training-records/{record.id}/media"
    upload = lambda actor: client(actor).post(
        url, {"file": SimpleUploadedFile("a.jpg", b"bytes")}, format="multipart"
    )
    owner = account("13642999998", Role.Code.OWNER)
    owner_coach = account("13642999997", Role.Code.OWNER, Role.Code.COACH)
    Coach.objects.create(account=owner_coach, name="other")
    assert upload(owner).status_code == 403
    assert upload(member_user).status_code == 403
    assert upload(owner_coach).status_code == 403

    course.coach.status = Coach.Status.DISABLED
    course.coach.save(update_fields=["status"])
    inactive = upload(coach)
    assert inactive.status_code == 409 and inactive.json()["error"]["code"] == "profile_inactive"
    course.coach.status = Coach.Status.ACTIVE
    course.coach.save(update_fields=["status"])
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = timezone.now()
    course.cancelled_by = owner
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])
    cancelled = upload(coach)
    assert cancelled.status_code == 409 and cancelled.json()["error"]["code"] == "course_cancelled"
    assert not record.media_items.exists()


def test_reorder_and_delete_preflight_never_construct_storage_before_404_403_409(
    monkeypatch,
):
    coach, member_user, course, record = context(9)
    owner = account("13642999989", Role.Code.OWNER)
    outsider, _, _, _ = context(19)
    item = media(
        coach,
        record,
        key="training-records/9/" + "9" * 32,
    )
    calls = []

    def unavailable_storage():
        calls.append("constructed")
        raise ConflictError(
            code="media_storage_unavailable",
            message="storage must not be constructed before write preflight",
        )

    monkeypatch.setattr("interfaces.api.training.views._storage", unavailable_storage)
    reorder_url = f"/api/v1/training-records/{record.id}/media-order"
    delete_url = f"/api/v1/training-records/{record.id}/media/{item.id}"

    for actor, expected in (
        (outsider, (404, "resource_not_found")),
        (owner, (403, "permission_denied")),
        (member_user, (403, "permission_denied")),
    ):
        reordered = client(actor).put(
            reorder_url, {"media_ids": [item.id]}, format="json"
        )
        deleted = client(actor).delete(delete_url)
        assert (reordered.status_code, reordered.json()["error"]["code"]) == expected
        assert (deleted.status_code, deleted.json()["error"]["code"]) == expected

    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = timezone.now()
    course.cancelled_by = owner
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])
    reordered = client(coach).put(
        reorder_url, {"media_ids": [item.id]}, format="json"
    )
    deleted = client(coach).delete(delete_url)
    assert (reordered.status_code, reordered.json()["error"]["code"]) == (
        409,
        "course_cancelled",
    )
    assert (deleted.status_code, deleted.json()["error"]["code"]) == (
        409,
        "course_cancelled",
    )
    assert calls == []
    item.refresh_from_db()
    assert item.storage_state == TrainingRecordMedia.StorageState.READY


def test_media_order_and_cursor_ties_are_stable_and_strict():
    coach, _, _, record = context(7)
    first = media(coach, record, key="a", order=0)
    second = media(coach, record, key="b", order=0)
    page1 = client(coach).get(f"/api/v1/training-records/{record.id}/media?page_size=1")
    cursor = parse_qs(urlparse(page1.json()["links"]["next"]).query)["cursor"][0]
    page2 = client(coach).get(f"/api/v1/training-records/{record.id}/media?page_size=1&cursor={cursor}")
    assert {page1.json()["data"][0]["id"], page2.json()["data"][0]["id"]} == {str(first.id), str(second.id)}
    assert client(coach).get(f"/api/v1/training-records/{record.id}/media?cursor={cursor}x").status_code == 400
    payload, signature = cursor.rsplit(":", 1)
    for bad_cursor in (f"x{payload[1:]}:{signature}", f"{payload}:{signature[:-1]}x", f"{payload}=:{signature}"):
        assert client(coach).get(
            f"/api/v1/training-records/{record.id}/media?cursor={bad_cursor}"
        ).status_code == 400
    ordered = client(coach).put(f"/api/v1/training-records/{record.id}/media-order",
                                {"media_ids": [second.id, first.id]}, format="json")
    assert ordered.status_code == 200
    assert [item["id"] for item in ordered.json()["data"]] == [str(second.id), str(first.id)]
    assert client(coach).put(f"/api/v1/training-records/{record.id}/media-order",
                             {"media_ids": [str(first.id)]}, format="json").status_code == 400


@pytest.mark.parametrize(
    "text",
    ["2026-08-11T08:00:00+00:00", "2026-08-11T16:00:00+08:00", "2026-08-11T08:00:00.000000Z"],
)
def test_validly_signed_media_cursor_rejects_equivalent_noncanonical_time(text):
    coach, _, _, record = context(20)
    cursor = signed_cursor({"id": 1, "sort_order": 0, "uploaded_at": text})
    response = client(coach).get(f"/api/v1/training-records/{record.id}/media?cursor={cursor}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_media_query_and_multipart_fields_are_strict():
    coach, _, _, record = context(30)
    assert client(coach).get(f"/api/v1/training-records/{record.id}/media?unknown=1").status_code == 400
    assert client(coach).get(f"/api/v1/training-records/{record.id}/media?page_size=01").status_code == 400
    assert client(coach).get(f"/api/v1/training-records/{record.id}/media?page_size=100").status_code == 200
    response = client(coach).post(
        f"/api/v1/training-records/{record.id}/media",
        {
            "file": SimpleUploadedFile(
                "a.jpg", MINIMAL_JPEG, content_type="image/jpeg"
            ),
            "storage_key": "forbidden",
        },
        format="multipart",
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"]["fields"]["storage_key"][0]["code"] == "unknown_field"
    assert not record.media_items.exists()
    duplicate = client(coach).post(
        f"/api/v1/training-records/{record.id}/media",
        {"file": [SimpleUploadedFile("a.jpg", b"a"), SimpleUploadedFile("b.jpg", b"b")]},
        format="multipart",
    )
    assert duplicate.status_code == 400

    item = media(coach, record, key="detail")
    assert client(coach).get(
        f"/api/v1/training-records/{record.id}/media/{item.id}?unknown=1"
    ).status_code == 400


def test_all_media_writes_enforce_csrf_and_valid_token_reaches_fail_closed_upload():
    coach, _, _, record = context(40)
    item = media(coach, record, key="key")
    protected = client(coach, csrf=True)
    cases = [
        ("post", f"/api/v1/training-records/{record.id}/media",
         {"file": SimpleUploadedFile("a.jpg", b"bytes")}, "multipart"),
        ("put", f"/api/v1/training-records/{record.id}/media-order",
         {"media_ids": [item.id]}, "json"),
        ("delete", f"/api/v1/training-records/{record.id}/media/{item.id}", None, None),
    ]
    for method, url, data, format_name in cases:
        kwargs = {"format": format_name} if format_name else {}
        assert getattr(protected, method)(url, data, **kwargs).status_code == 403

    protected.get("/api/v1/auth/session")
    token = protected.cookies["csrftoken"].value
    response = protected.post(
        f"/api/v1/training-records/{record.id}/media",
        {"file": SimpleUploadedFile("b.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 201


@pytest.mark.parametrize("name,payload,content_type", [
    ("a.jpg", MINIMAL_JPEG, "image/jpeg"),
    ("a.png", MINIMAL_PNG, "image/png"),
    ("a.webp", MINIMAL_WEBP, "image/webp"),
    ("a.mp4", MINIMAL_MP4, "video/mp4"),
    ("a.mov", MINIMAL_QUICKTIME, "video/quicktime"),
])
def test_supported_magic_uploads_201_without_exposing_key(name, payload, content_type):
    coach, _, _, record = context(50)
    response = client(coach).post(
        f"/api/v1/training-records/{record.id}/media",
        {"file": SimpleUploadedFile(name, payload, content_type=content_type)}, format="multipart",
    )
    assert response.status_code == 201
    assert "storage_key" not in response.json()["data"]


def test_original_filename_is_clean_display_metadata_and_never_part_of_storage_key(
    storage_boundary,
):
    coach, _, _, record = context(55)
    response = client(coach).post(
        f"/api/v1/training-records/{record.id}/media",
        {
            "file": SimpleUploadedFile(
                "../../secret-name.jpg",
                MINIMAL_JPEG,
                content_type="image/jpeg",
            )
        },
        format="multipart",
    )
    assert response.status_code == 201
    assert response.json()["data"]["original_filename"] == "secret-name.jpg"
    assert all("secret-name" not in key for key in storage_boundary.objects)
    assert response.json()["data"]["expires_at"].endswith("Z")


@pytest.mark.parametrize("payload,content_type", [
    (b"", "image/jpeg"),
    (b"not-an-image", "image/jpeg"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\xff\xd8\xff\xd9", "image/jpeg"),
    (MINIMAL_JPEG[:-1], "image/jpeg"),
    (b"\xff\xd8\xff\xd9\x89PNG\r\n\x1a\n", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\nrest", "image/jpeg"),
    (b"\x00\x00\x00\x08ftyp", "video/mp4"),
    (b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic", "video/mp4"),
    (b"\x00\x00\x00\x18ftypJUNK\x00\x00\x00\x00JUNKJUNK", "video/mp4"),
    (b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00", "video/mp4"),
])
def test_empty_forged_truncated_polyglot_or_mismatched_upload_is_400(payload, content_type):
    coach, _, _, record = context(60)
    response = client(coach).post(
        f"/api/v1/training-records/{record.id}/media",
        {"file": SimpleUploadedFile("unsafe.bin", payload, content_type=content_type)}, format="multipart",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_media_file"
    assert not record.media_items.exists()


def test_storage_put_presign_and_delete_failures_are_stable_503(storage_boundary):
    coach, _, _, record = context(70)
    url = f"/api/v1/training-records/{record.id}/media"
    storage_boundary.fail_put = True
    failed = client(coach).post(
        url, {"file": SimpleUploadedFile("a.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    assert failed.status_code == 503 and failed.json()["error"]["code"] == "media_storage_unavailable"
    storage_boundary.fail_put = False
    created = client(coach).post(
        url, {"file": SimpleUploadedFile("b.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    media_id = created.json()["data"]["id"]
    storage_boundary.fail_presign = True
    read = client(coach).get(f"{url}/{media_id}")
    assert read.status_code == 503 and read.json()["error"]["code"] == "media_storage_unavailable"
    storage_boundary.fail_presign = False; storage_boundary.fail_delete = True
    deleted = client(coach).delete(f"{url}/{media_id}")
    assert deleted.status_code == 503 and deleted.json()["error"]["code"] == "media_storage_unavailable"
    assert client(coach).get(f"{url}/{media_id}").status_code == 404


def test_streaming_size_limit_returns_413_before_storage_put(storage_boundary):
    coach, _, _, record = context(80)
    limited = replace(settings.MEDIA_STORAGE, max_file_bytes=3)
    with override_settings(MEDIA_STORAGE=limited):
        response = client(coach).post(
            f"/api/v1/training-records/{record.id}/media",
            {"file": SimpleUploadedFile("a.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
            format="multipart",
        )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "media_file_too_large"
    assert storage_boundary.objects == {}
    assert not record.media_items.exists()


def test_upload_handler_stops_at_first_overflow_chunk_without_reading_the_tail():
    class ObservableChunks:
        def __init__(self):
            self.reads = 0

        def __iter__(self):
            for chunk in (b"abc", b"def", b"tail-must-not-be-read"):
                self.reads += 1
                yield chunk

    source = ObservableChunks()
    handler = LimitedMediaUploadHandler(None, max_bytes=5)
    with pytest.raises(MediaFileTooLarge):
        for start, chunk in enumerate(source):
            handler.receive_data_chunk(chunk, start)
    assert source.reads == 2
    assert handler.received == 6


def _install_media_finalize_failure(event):
    trigger = "task53_fail_training_media_trigger"
    with connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute(
                f"DROP TRIGGER IF EXISTS {trigger} ON training_trainingrecordmedia"
            )
            cursor.execute(
                """
                CREATE OR REPLACE FUNCTION pg_temp.task53_fail_training_media()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'task53 forced finalize failure'; END
                $$
                """
            )
            cursor.execute(
                f"CREATE TRIGGER {trigger} BEFORE {event} ON "
                "training_trainingrecordmedia FOR EACH ROW EXECUTE FUNCTION "
                "pg_temp.task53_fail_training_media()"
            )
        else:
            cursor.execute(f"DROP TRIGGER IF EXISTS {trigger}")
            cursor.execute(
                f"CREATE TRIGGER {trigger} BEFORE {event} ON "
                "training_trainingrecordmedia BEGIN "
                "SELECT RAISE(ABORT, 'task53 forced finalize failure'); END"
            )


def _drop_media_finalize_failure():
    trigger = "task53_fail_training_media_trigger"
    with connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute(
                f"DROP TRIGGER IF EXISTS {trigger} ON training_trainingrecordmedia"
            )
        else:
            cursor.execute(f"DROP TRIGGER IF EXISTS {trigger}")


def test_upload_and_delete_finalize_database_failures_are_exact_503_and_not_fake_success(
    storage_boundary,
):
    coach, _, _, record = context(81)
    url = f"/api/v1/training-records/{record.id}/media"
    _install_media_finalize_failure("INSERT")
    try:
        uploaded = client(coach).post(
            url,
            {
                "file": SimpleUploadedFile(
                    "a.jpg", MINIMAL_JPEG, content_type="image/jpeg"
                )
            },
            format="multipart",
        )
    finally:
        _drop_media_finalize_failure()
    assert uploaded.status_code == 503
    assert uploaded.json()["error"]["code"] == "media_persistence_unavailable"
    assert not record.media_items.exists()
    assert len(storage_boundary.objects) == 1

    item = media(coach, record, key="training-records/81/" + "a" * 32)
    storage_boundary.objects[item.storage_key] = (
        b"\xff\xd8\xff\xd9",
        4,
        "image/jpeg",
    )
    _install_media_finalize_failure("DELETE")
    try:
        deleted = client(coach).delete(f"{url}/{item.id}")
    finally:
        _drop_media_finalize_failure()
    assert deleted.status_code == 503
    assert deleted.json()["error"]["code"] == "media_persistence_unavailable"
    item.refresh_from_db()
    assert item.storage_state == TrainingRecordMedia.StorageState.PENDING_DELETE
    assert item.storage_key == "training-records/81/" + "a" * 32
    assert item.storage_key not in storage_boundary.objects


@pytest.mark.skipif(
    os.environ.get("RUN_MINIO_INTEGRATION") != "1",
    reason="real MinIO is opt-in",
)
def test_root_session_csrf_minio_jpeg_mp4_three_role_urls_and_delete_cleanup(
    monkeypatch,
):
    import boto3

    from config.media_storage import load_media_storage_config
    from infrastructure.storage.s3 import S3FileStorage

    coach, member, _, record = context(90)
    owner = account("13642999990", Role.Code.OWNER)
    outsider = account("13642999991", Role.Code.COACH)
    Coach.objects.create(account=outsider, name="outside-course-scope")
    config = load_media_storage_config(os.environ)
    delegate = S3FileStorage(config)

    class CountingStorage:
        def __init__(self):
            self.presigned = []

        def put(self, **kwargs):
            return delegate.put(**kwargs)

        def delete(self, **kwargs):
            return delegate.delete(**kwargs)

        def temporary_get_url(self, **kwargs):
            self.presigned.append(kwargs["storage_key"])
            return delegate.temporary_get_url(**kwargs)

    storage = CountingStorage()
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: storage)
    observer = boto3.client(
        "s3",
        endpoint_url=config.endpoint_url,
        region_name=config.region,
        aws_access_key_id=config.access_key_id,
        aws_secret_access_key=config.secret_access_key,
    )
    prefix = f"training-records/{record.id}/"

    def authenticated_session(actor):
        result = APIClient(enforce_csrf_checks=True)
        anonymous = result.get("/api/v1/auth/session")
        assert anonymous.status_code == 401
        token = anonymous.cookies["csrftoken"].value
        login = result.post(
            "/api/v1/auth/session",
            {"login": actor.mobile, "password": "Media-api-password-42"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert login.status_code == 200
        return result

    coach_client = authenticated_session(coach)
    member_client = authenticated_session(member)
    owner_client = authenticated_session(owner)
    outsider_client = authenticated_session(outsider)
    media_url = f"/api/v1/training-records/{record.id}/media"
    created_ids = []
    cleanup_errors = []
    try:
        for name, payload, content_type in (
            ("proof.jpg", MINIMAL_JPEG, "image/jpeg"),
            ("proof.mp4", MINIMAL_MP4, "video/mp4"),
        ):
            response = coach_client.post(
                media_url,
                {"file": SimpleUploadedFile(name, payload, content_type=content_type)},
                format="multipart",
                HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
            )
            assert response.status_code == 201
            assert "storage_key" not in response.json()["data"]
            created_ids.append(response.json()["data"]["id"])

        for actor_client in (owner_client, coach_client, member_client):
            response = actor_client.get(media_url)
            assert response.status_code == 200
            assert [item["id"] for item in response.json()["data"]] == created_ids
            for item, expected in zip(
                response.json()["data"],
                (MINIMAL_JPEG, MINIMAL_MP4),
                strict=True,
            ):
                assert "storage_key" not in item
                assert item["expires_at"].endswith("Z")
                with urlopen(item["access_url"], timeout=5) as downloaded:
                    assert downloaded.read() == expected

        calls_before_outsider = tuple(storage.presigned)
        assert outsider_client.get(media_url).status_code == 404
        assert tuple(storage.presigned) == calls_before_outsider

        for media_id in created_ids:
            deleted = coach_client.delete(
                f"{media_url}/{media_id}",
                HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
            )
            assert deleted.status_code == 204
        assert observer.list_objects_v2(
            Bucket=config.bucket, Prefix=prefix
        ).get("KeyCount", 0) == 0
    finally:
        for item in observer.list_objects_v2(
            Bucket=config.bucket, Prefix=prefix
        ).get("Contents", []):
            try:
                observer.delete_object(Bucket=config.bucket, Key=item["Key"])
            except Exception as error:
                cleanup_errors.append(type(error).__name__)
        if observer.list_objects_v2(
            Bucket=config.bucket, Prefix=prefix
        ).get("KeyCount", 0):
            cleanup_errors.append("residue")
        if cleanup_errors:
            raise AssertionError("real MinIO cleanup failed: " + ",".join(cleanup_errors))
