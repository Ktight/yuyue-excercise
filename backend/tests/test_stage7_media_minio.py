from dataclasses import replace
from datetime import timedelta
from io import BytesIO
import os

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.training.models import MediaStorageOperation, TrainingRecord, TrainingRecordMedia
from application.media_storage_workflows import retry_due_media_storage_operations
from config.media_storage import load_media_storage_config
from infrastructure.storage.s3 import S3FileStorage
from backend.tests.test_training_media_api import (
    MINIMAL_JPEG, _drop_media_finalize_failure, _install_media_finalize_failure,
    client, context,
)


pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in"),
]


def test_real_minio_missing_bucket_presign_is_not_reported_as_a_usable_url(monkeypatch):
    record_id = int(os.environ["STAGE7_OBJECT_RECORD_ID"])
    expected_prefix = os.environ["STAGE7_OBJECT_PREFIX"]
    coach, _, course, old_record = context(954)
    old_record.delete()
    record = TrainingRecord.objects.create(id=record_id, course=course, action_teaching="stage7")
    config = load_media_storage_config(os.environ)
    good = S3FileStorage(config)
    key = f"{expected_prefix}{'a' * 32}"
    assert key.startswith(f"training-records/{record.id}/")
    good.put(storage_key=key, stream=__import__("io").BytesIO(MINIMAL_JPEG), size=len(MINIMAL_JPEG), content_type="image/jpeg")
    media = TrainingRecordMedia.objects.create(
        record=record, media_type="image", storage_key=key,
        original_filename="proof.jpg", file_size=len(MINIMAL_JPEG), uploaded_by=coach,
    )
    bad = S3FileStorage(replace(config, bucket=f"missing-stage7-{record_id}"))
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: bad)
    try:
        response = client(coach).get(f"/api/v1/training-records/{record.id}/media")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "media_storage_unavailable"
        assert TrainingRecordMedia.objects.filter(id=media.id, storage_key=key).exists()
    finally:
        good.delete(storage_key=key)


def _record(record_id):
    coach, _, course, old_record = context(record_id % 10000)
    old_record.delete()
    return coach, TrainingRecord.objects.create(
        id=record_id, course=course, action_teaching="stage7"
    )


def _storage_pair(record_id):
    config = load_media_storage_config(os.environ)
    return S3FileStorage(config), S3FileStorage(
        replace(config, bucket=f"missing-stage7-{record_id}")
    )


def _prefix_keys(storage, prefix):
    response = storage._client.list_objects_v2(Bucket=storage._config.bucket, Prefix=prefix)
    return tuple(sorted(item["Key"] for item in response.get("Contents", [])))


def test_real_minio_put_and_delete_failures_recover_through_worker(monkeypatch):
    record_id = int(os.environ["STAGE7_OBJECT_RECORD_ID"])
    prefix = os.environ["STAGE7_OBJECT_PREFIX"]
    coach, record = _record(record_id)
    good, bad = _storage_pair(record_id)
    url = f"/api/v1/training-records/{record.id}/media"
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: bad)
    failed_put = client(coach).post(
        url, {"file": SimpleUploadedFile("proof.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    assert (failed_put.status_code, failed_put.json()["error"]["code"]) == (503, "media_storage_unavailable")
    operation = MediaStorageOperation.objects.get(operation_type="upload_cleanup")
    assert (operation.record_id, operation.state, operation.storage_key.startswith(prefix)) == (record.id, "pending", True)
    assert not record.media_items.exists() and _prefix_keys(good, prefix) == ()
    operation.next_attempt_at = timezone.now() - timedelta(seconds=1); operation.save(update_fields=["next_attempt_at"])
    assert retry_due_media_storage_operations(storage=good)[0].status == "completed"
    assert not MediaStorageOperation.objects.exists()

    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: good)
    created = client(coach).post(
        url, {"file": SimpleUploadedFile("proof.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    assert created.status_code == 201
    media = TrainingRecordMedia.objects.get(id=created.json()["data"]["id"])
    assert _prefix_keys(good, prefix) == (media.storage_key,)
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: bad)
    failed_delete = client(coach).delete(f"{url}/{media.id}")
    assert (failed_delete.status_code, failed_delete.json()["error"]["code"]) == (503, "media_storage_unavailable")
    media.refresh_from_db(); operation = MediaStorageOperation.objects.get(operation_type="delete")
    assert (media.storage_state, operation.state, operation.storage_key) == ("pending_delete", "pending", media.storage_key)
    assert client(coach).get(f"{url}/{media.id}").status_code == 404
    operation.next_attempt_at = timezone.now() - timedelta(seconds=1); operation.save(update_fields=["next_attempt_at"])
    assert retry_due_media_storage_operations(storage=good)[0].status == "completed"
    assert not TrainingRecordMedia.objects.filter(id=media.id).exists()
    assert not MediaStorageOperation.objects.exists() and _prefix_keys(good, prefix) == ()


def test_real_minio_finalize_failures_and_expired_crash_facts_recover(monkeypatch):
    record_id = int(os.environ["STAGE7_OBJECT_RECORD_ID"])
    prefix = os.environ["STAGE7_OBJECT_PREFIX"]
    coach, record = _record(record_id)
    good, _ = _storage_pair(record_id)
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: good)
    url = f"/api/v1/training-records/{record.id}/media"
    _install_media_finalize_failure("INSERT")
    try:
        failed = client(coach).post(
            url, {"file": SimpleUploadedFile("proof.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
            format="multipart",
        )
    finally:
        _drop_media_finalize_failure()
    assert (failed.status_code, failed.json()["error"]["code"]) == (503, "media_persistence_unavailable")
    operation = MediaStorageOperation.objects.get(operation_type="upload_cleanup")
    assert _prefix_keys(good, prefix) == (operation.storage_key,)
    operation.next_attempt_at = timezone.now() - timedelta(seconds=1); operation.save(update_fields=["next_attempt_at"])
    assert retry_due_media_storage_operations(storage=good)[0].status == "completed"
    assert _prefix_keys(good, prefix) == () and not MediaStorageOperation.objects.exists()

    crash_key = f"{prefix}{'b' * 32}"
    good.put(storage_key=crash_key, stream=BytesIO(MINIMAL_JPEG), size=len(MINIMAL_JPEG), content_type="image/jpeg")
    crash = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="processing", record=record,
        storage_key=crash_key, next_attempt_at=timezone.now() - timedelta(seconds=1),
    )
    assert retry_due_media_storage_operations(storage=good)[0].status == "completed"
    assert not MediaStorageOperation.objects.filter(id=crash.id).exists() and _prefix_keys(good, prefix) == ()

    created = client(coach).post(
        url, {"file": SimpleUploadedFile("proof.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    media = TrainingRecordMedia.objects.get(id=created.json()["data"]["id"])
    _install_media_finalize_failure("DELETE")
    try:
        failed_delete = client(coach).delete(f"{url}/{media.id}")
    finally:
        _drop_media_finalize_failure()
    assert (failed_delete.status_code, failed_delete.json()["error"]["code"]) == (503, "media_persistence_unavailable")
    media.refresh_from_db(); operation = MediaStorageOperation.objects.get(operation_type="delete")
    assert media.storage_state == "pending_delete" and _prefix_keys(good, prefix) == ()
    operation.next_attempt_at = timezone.now() - timedelta(seconds=1); operation.save(update_fields=["next_attempt_at"])
    assert retry_due_media_storage_operations(storage=good)[0].status == "completed"
    assert not TrainingRecordMedia.objects.filter(id=media.id).exists() and not MediaStorageOperation.objects.exists()
