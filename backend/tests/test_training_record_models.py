from datetime import timedelta
import re

import pytest
from django.db import IntegrityError, connection, models, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course, CourseParticipant
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def make_course(prefix="record"):
    coach = Coach.objects.create(name=f"教练-{prefix}")
    member = Member.objects.create(name=f"会员-{prefix}")
    venue = Venue.objects.create(name=f"场馆-{prefix}", address="地址", status="active")
    starts_at = timezone.now() + timedelta(hours=1)
    course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=1),
    )
    return course


def make_record(prefix="record", **overrides):
    values = {"course": make_course(prefix), "action_teaching": "深蹲教学"}
    values.update(overrides)
    return TrainingRecord.objects.create(**values)


def make_uploader(prefix="record"):
    return UserAccount.objects.create_user(
        mobile=f"13937{prefix:0>5}"[-11:],
        password="Training-record-password-42",
    )


def sqlite_integrity_identity(error):
    message = str(error)
    unique = re.fullmatch(
        r"UNIQUE constraint failed: ([A-Za-z0-9_]+\.[A-Za-z0-9_]+(?:, [A-Za-z0-9_]+\.[A-Za-z0-9_]+)*)",
        message,
    )
    if unique:
        return ("unique", tuple(unique.group(1).split(", ")))
    check = re.fullmatch(r"CHECK constraint failed: ([A-Za-z0-9_]+)", message)
    if check:
        return ("check", check.group(1))
    pytest.fail(f"unknown SQLite integrity error identity: {message}")


def assert_integrity_identity(error, *, postgres_constraint, sqlite_identity):
    if connection.vendor == "postgresql":
        assert error.__cause__.diag.constraint_name == postgres_constraint
        return
    assert sqlite_integrity_identity(error) == sqlite_identity


def make_media(prefix="record", **overrides):
    values = {
        "record": make_record(prefix),
        "media_type": "image",
        "storage_key": f"records/{prefix}/image.jpg",
        "original_filename": "训练照.jpg",
        "file_size": 123,
        "uploaded_by": make_uploader(prefix),
        "sort_order": 0,
    }
    values.update(overrides)
    return TrainingRecordMedia.objects.create(**values)


def test_training_record_and_media_store_only_baseline_facts():
    record = make_record(
        action_teaching="动作",
        exercise_rationale="思路",
        diet_guidance="饮食",
        completion_notes="完成情况",
        follow_up_advice="后续建议",
    )
    uploader = make_uploader("1")
    media = TrainingRecordMedia.objects.create(
        record=record,
        media_type="image",
        storage_key="records/1/image.jpg",
        original_filename="训练照.jpg",
        file_size=123,
        uploaded_by=uploader,
        sort_order=0,
    )

    record.refresh_from_db()
    media.refresh_from_db()
    assert record.course_id == record.course.id
    assert media.record_id == record.id
    assert media.uploaded_by_id == uploader.id
    assert media.uploaded_at is not None
    assert media.updated_at is not None
    assert not hasattr(media, "file")
    assert {field.name for field in TrainingRecord._meta.fields} == {
        "id",
        "course",
        "member",
        "action_teaching",
        "exercise_rationale",
        "diet_guidance",
        "completion_notes",
        "follow_up_advice",
        "created_at",
        "updated_at",
    }
    assert {field.name for field in TrainingRecordMedia._meta.fields} == {
        "id",
        "record",
        "media_type",
        "storage_key",
        "original_filename",
        "file_size",
        "uploaded_by",
        "uploaded_at",
        "updated_at",
        "sort_order",
        "storage_state",
    }
    sort_order_field = TrainingRecordMedia._meta.get_field("sort_order")
    assert isinstance(sort_order_field, models.PositiveBigIntegerField)
    assert any(
        getattr(validator, "limit_value", None) == 0
        for validator in sort_order_field.validators
    )


@pytest.mark.parametrize("field", ["action_teaching", "exercise_rationale", "diet_guidance"])
def test_each_teaching_content_field_independently_satisfies_record_constraint(field):
    record = make_record(**{field: "已填写"})
    assert getattr(record, field) == "已填写"


def test_one_course_has_at_most_one_training_record_per_member():
    course = make_course("unique")
    primary = TrainingRecord.objects.create(course=course, action_teaching="第一份")
    secondary = Member.objects.create(name="第二位会员")
    CourseParticipant.objects.create(course=course, member=secondary)
    second = TrainingRecord.objects.create(
        course=course,
        member=secondary,
        action_teaching="第二份",
    )

    assert primary.member_id == course.member_id
    assert second.member_id == secondary.id

    with pytest.raises(IntegrityError) as caught:
        with transaction.atomic():
            TrainingRecord.objects.create(course=course, action_teaching="重复")

    assert_integrity_identity(
        caught.value,
        postgres_constraint="training_record_course_member_uniq",
        sqlite_identity=(
            "unique",
            (
                "training_trainingrecord.course_id",
                "training_trainingrecord.member_id",
            ),
        ),
    )
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(
            cursor, TrainingRecord._meta.db_table
        )
    matching_unique = [
        name
        for name, details in constraints.items()
        if details["unique"] and details["columns"] == ["course_id", "member_id"]
    ]
    assert len(matching_unique) == 1


def test_record_rejects_all_empty_teaching_content_with_named_constraint():
    with pytest.raises(IntegrityError) as caught:
        with transaction.atomic():
            make_record(
                "empty",
                action_teaching="",
                exercise_rationale="",
                diet_guidance="",
                completion_notes="只有完成情况",
                follow_up_advice="只有后续建议",
            )

    assert_integrity_identity(
        caught.value,
        postgres_constraint="training_record_content_present",
        sqlite_identity=("check", "training_record_content_present"),
    )


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"media_type": "audio"}, "training_media_type_valid"),
        ({"file_size": -1}, "training_media_size_nonnegative"),
        ({"sort_order": -1}, "training_media_order_nonnegative"),
    ],
)
def test_media_rejects_invalid_type_size_or_order_with_named_constraint(overrides, constraint):
    with pytest.raises(IntegrityError) as caught:
        with transaction.atomic():
            make_media(constraint, **overrides)

    sqlite_identity = (
        ("check", "sort_order")
        if constraint == "training_media_order_nonnegative"
        else ("check", constraint)
    )
    assert_integrity_identity(
        caught.value,
        postgres_constraint=constraint,
        sqlite_identity=sqlite_identity,
    )


def test_sqlite_integrity_parser_rejects_identities_that_fooled_substring_matching():
    composite = IntegrityError(
        "UNIQUE constraint failed: training_trainingrecord.course_id, training_trainingrecord.id"
    )
    prefixed = IntegrityError("CHECK constraint failed: xtraining_record_content_present")

    assert sqlite_integrity_identity(composite) == (
        "unique",
        ("training_trainingrecord.course_id", "training_trainingrecord.id"),
    )
    assert sqlite_integrity_identity(prefixed) == (
        "check",
        "xtraining_record_content_present",
    )
    assert sqlite_integrity_identity(composite) != (
        "unique",
        ("training_trainingrecord.course_id",),
    )
    assert sqlite_integrity_identity(prefixed) != (
        "check",
        "training_record_content_present",
    )


def test_all_explicit_named_checks_exist_on_the_expected_database_columns():
    expected = {
        "training_record_content_present": {
            "action_teaching",
            "exercise_rationale",
            "diet_guidance",
        },
        "training_media_type_valid": {"media_type"},
        "training_media_size_nonnegative": {"file_size"},
        "training_media_order_nonnegative": {"sort_order"},
    }
    table_by_constraint = {
        "training_record_content_present": TrainingRecord._meta.db_table,
        "training_media_type_valid": TrainingRecordMedia._meta.db_table,
        "training_media_size_nonnegative": TrainingRecordMedia._meta.db_table,
        "training_media_order_nonnegative": TrainingRecordMedia._meta.db_table,
    }
    with connection.cursor() as cursor:
        for name, columns in expected.items():
            constraints = connection.introspection.get_constraints(
                cursor, table_by_constraint[name]
            )
            assert constraints[name]["check"] is True
            assert set(constraints[name]["columns"]) == columns


def test_duplicate_media_sort_order_is_legal_and_order_index_exists():
    record = make_record("duplicate-order")
    uploader = make_uploader("20")
    first = TrainingRecordMedia.objects.create(
        record=record,
        media_type="image",
        storage_key="records/order/first.jpg",
        original_filename="first.jpg",
        file_size=1,
        uploaded_by=uploader,
        sort_order=7,
    )
    second = TrainingRecordMedia.objects.create(
        record=record,
        media_type="video",
        storage_key="records/order/second.mp4",
        original_filename="second.mp4",
        file_size=2,
        uploaded_by=uploader,
        sort_order=7,
    )

    assert first.sort_order == second.sort_order == 7
    assert [index.name for index in TrainingRecordMedia._meta.indexes] == ["training_media_order_idx"]
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(
            cursor, TrainingRecordMedia._meta.db_table
        )
    assert constraints["training_media_order_idx"]["index"] is True
    assert constraints["training_media_order_idx"]["columns"] == [
        "record_id",
        "sort_order",
        "uploaded_at",
    ]


def assert_only_protected_by(target, expected):
    with pytest.raises(ProtectedError) as caught:
        with transaction.atomic():
            target.delete()
    assert set(caught.value.protected_objects) == {expected}


def test_course_is_protected_only_by_its_training_record():
    record = make_record("protect-course")
    assert TrainingRecord._meta.get_field("course").remote_field.on_delete is models.PROTECT
    assert_only_protected_by(record.course, record)


def test_record_is_protected_only_by_its_media():
    media = make_media("protect-record")
    assert TrainingRecordMedia._meta.get_field("record").remote_field.on_delete is models.PROTECT
    assert_only_protected_by(media.record, media)


def test_uploader_is_protected_only_by_uploaded_media():
    media = make_media("protect-uploader")
    assert TrainingRecordMedia._meta.get_field("uploaded_by").remote_field.on_delete is models.PROTECT
    assert_only_protected_by(media.uploaded_by, media)
