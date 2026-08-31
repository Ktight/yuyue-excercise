from datetime import timedelta
import re

import pytest
from django.db import IntegrityError, connection, models, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import MediaStorageOperation, TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def context(suffix="operation"):
    coach = Coach.objects.create(name=f"教练-{suffix}")
    member = Member.objects.create(name=f"会员-{suffix}")
    venue = Venue.objects.create(name=f"场馆-{suffix}", address="地址", status="active")
    starts = timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=starts, ends_at=starts + timedelta(hours=1))
    record = TrainingRecord.objects.create(course=course, action_teaching="动作")
    uploader = UserAccount.objects.create_user(mobile=f"136{UserAccount.objects.count():08d}")
    media = TrainingRecordMedia.objects.create(
        record=record, media_type="image", storage_key=f"records/{record.id}/{suffix}",
        original_filename="photo.jpg", file_size=1, uploaded_by=uploader,
    )
    return record, media


def operation(*, suffix="operation", **overrides):
    record, media = context(suffix)
    values = {
        "operation_type": "delete", "state": "pending", "record": record,
        "media": media, "storage_key": media.storage_key,
    }
    values.update(overrides)
    return MediaStorageOperation.objects.create(**values)


def constraint_name(error):
    if connection.vendor == "postgresql":
        return error.__cause__.diag.constraint_name
    match = re.fullmatch(r"CHECK constraint failed: ([A-Za-z0-9_]+)", str(error))
    if match:
        return match.group(1)
    unique = re.fullmatch(
        r"UNIQUE constraint failed: ([A-Za-z0-9_]+\.[A-Za-z0-9_]+(?:, [A-Za-z0-9_]+\.[A-Za-z0-9_]+)*)",
        str(error),
    )
    if unique:
        return ("unique", tuple(unique.group(1).split(", ")))
    return str(error)


def assert_constraint(expected, create, sqlite_expected=None):
    with pytest.raises(IntegrityError) as caught:
        with transaction.atomic():
            create()
    assert constraint_name(caught.value) == (
        expected if connection.vendor == "postgresql" or sqlite_expected is None else sqlite_expected
    )


def test_media_state_and_storage_operation_store_only_frozen_facts():
    record, media = context("shape")
    item = MediaStorageOperation.objects.create(
        operation_type="delete", state="processing", record=record, media=media,
        storage_key=media.storage_key, attempts=2,
        next_attempt_at=timezone.now() + timedelta(minutes=1), last_error="timeout",
    )
    media.refresh_from_db()
    assert media.storage_state == TrainingRecordMedia.StorageState.READY
    assert item.record_id == record.id and item.media_id == media.id
    assert item.created_at and item.updated_at
    assert {field.name for field in MediaStorageOperation._meta.fields} == {
        "id", "operation_type", "state", "company", "record", "media", "media_reference",
        "class_record", "class_media", "storage_key",
        "attempts", "next_attempt_at", "last_error", "created_at", "updated_at",
    }
    assert isinstance(MediaStorageOperation._meta.get_field("attempts"), models.BigIntegerField)
    assert set(dict(TrainingRecordMedia._meta.get_field("storage_state").choices)) == {"ready", "pending_delete"}
    assert set(dict(MediaStorageOperation._meta.get_field("operation_type").choices)) == {"upload_cleanup", "delete"}
    assert set(dict(MediaStorageOperation._meta.get_field("state").choices)) == {"pending", "processing"}
    assert MediaStorageOperation._meta.get_field("record").remote_field.on_delete is models.PROTECT
    assert MediaStorageOperation._meta.get_field("media").remote_field.on_delete is models.PROTECT
    assert [index.name for index in MediaStorageOperation._meta.indexes] == ["training_op_due_idx"]


def test_named_constraints_and_due_index_exist_on_exact_columns():
    with connection.cursor() as cursor:
        operation_constraints = connection.introspection.get_constraints(
            cursor, MediaStorageOperation._meta.db_table
        )
        media_constraints = connection.introspection.get_constraints(
            cursor, TrainingRecordMedia._meta.db_table
        )
    expected_checks = {
        "training_op_type_valid": ["operation_type"],
        "training_op_state_valid": ["state"],
        "training_op_attempts_nonneg": ["attempts"],
        "training_op_required_refs": [
            "operation_type", "record_id", "media_id", "media_reference_id",
            "class_record_id", "class_media_id",
        ],
    }
    for name, columns in expected_checks.items():
        assert operation_constraints[name]["check"] is True
        assert set(operation_constraints[name]["columns"]) == set(columns)
    assert media_constraints["training_media_state_valid"]["check"] is True
    assert media_constraints["training_media_state_valid"]["columns"] == ["storage_state"]
    assert operation_constraints["training_op_type_key_uniq"]["unique"] is True
    assert operation_constraints["training_op_type_key_uniq"]["columns"] == ["operation_type", "storage_key"]
    assert operation_constraints["training_op_delete_media_uniq"]["unique"] is True
    assert operation_constraints["training_op_delete_media_uniq"]["columns"] == ["media_id"]
    assert operation_constraints["training_op_due_idx"]["index"] is True
    assert operation_constraints["training_op_due_idx"]["columns"] == [
        "state", "next_attempt_at", "created_at", "id",
    ]


@pytest.mark.parametrize(
    ("expected", "overrides"),
    [
        ("training_media_state_valid", {"storage_state": "uploading"}),
    ],
)
def test_media_rejects_invalid_storage_state(expected, overrides):
    _, media = context("bad-media-state")
    assert_constraint(expected, lambda: TrainingRecordMedia.objects.filter(id=media.id).update(**overrides))


@pytest.mark.parametrize(
    ("expected", "overrides"),
    [
        ("training_op_type_valid", {"operation_type": "copy"}),
        ("training_op_state_valid", {"state": "done"}),
        ("training_op_attempts_nonneg", {"attempts": -1}),
        ("training_op_required_refs", {"operation_type": "upload_cleanup", "record": None, "media": None}),
        ("training_op_required_refs", {"operation_type": "delete", "media": None}),
        ("training_op_required_refs", {"operation_type": "delete", "record": None}),
    ],
)
def test_operation_rejects_each_invalid_single_row_fact(expected, overrides):
    assert_constraint(expected, lambda: operation(suffix=expected, **overrides))


def test_operation_uniqueness_is_precise_for_type_key_and_delete_media():
    record, media = context("unique")
    upload = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup", state="pending", record=record,
        storage_key="upload/key",
    )
    assert_constraint(
        "training_op_type_key_uniq",
        lambda: MediaStorageOperation.objects.create(
            operation_type=upload.operation_type, state="pending", record=record,
            storage_key=upload.storage_key,
        ),
        ("unique", (
            "training_mediastorageoperation.operation_type",
            "training_mediastorageoperation.storage_key",
        )),
    )
    first = MediaStorageOperation.objects.create(
        operation_type="delete", state="pending", record=record,
        media=media, storage_key=media.storage_key,
    )
    assert_constraint(
        "training_op_delete_media_uniq",
        lambda: MediaStorageOperation.objects.create(
            operation_type="delete", state="pending", record=first.record,
            media=first.media, storage_key="another/key",
        ),
        ("unique", ("training_mediastorageoperation.media_id",)),
    )


def test_cross_table_mismatches_are_deliberately_not_database_constraints():
    first_record, media = context("cross-first")
    other_record, _ = context("cross-second")
    media.storage_state = "ready"
    media.save(update_fields=["storage_state"])
    item = MediaStorageOperation.objects.create(
        operation_type="delete", state="pending", record=other_record, media=media,
        storage_key="different/key",
    )
    assert item.record_id != media.record_id
    assert item.storage_key != media.storage_key
    assert media.storage_state == "ready"


def test_record_and_media_are_protected_by_operation_rows():
    item = operation(suffix="protect")
    for target in (item.record, item.media):
        with pytest.raises(ProtectedError) as caught:
            with transaction.atomic():
                target.delete()
        assert item in caught.value.protected_objects
