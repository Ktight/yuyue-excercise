from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.scheduling.models import CourseSchedule, CourseTemplate
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("category", "unknown"),
        ("difficulty", "unknown"),
        ("status", "unknown"),
    ],
)
def test_course_template_rejects_unknown_enum_values_at_the_database(field, value):
    company, *_ = v2_fixture()
    values = {
        "company": company,
        "name": f"非法模板-{field}",
        "category": CourseTemplate.Category.GROUP,
        "default_duration_minutes": 60,
        "default_capacity": 10,
        "difficulty": CourseTemplate.Difficulty.BEGINNER,
        "status": CourseTemplate.Status.ACTIVE,
        field: value,
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        CourseTemplate.objects.create(**values)


def test_non_private_course_template_requires_capacity_above_one():
    company, *_ = v2_fixture()

    with pytest.raises(IntegrityError), transaction.atomic():
        CourseTemplate.objects.create(
            company=company,
            name="错误容量团课",
            category=CourseTemplate.Category.GROUP,
            default_duration_minutes=60,
            default_capacity=1,
            difficulty=CourseTemplate.Difficulty.BEGINNER,
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("category_snapshot", "unknown"),
        ("creation_mode", "unknown"),
        ("status", "unknown"),
    ],
)
def test_course_schedule_rejects_unknown_enum_values_at_the_database(field, value):
    _, _, _, trainer, _, _, _, existing = v2_fixture()
    values = {
        "company": existing.company,
        "store": existing.store,
        "room": existing.room,
        "course_template": existing.course_template,
        "course_name_snapshot": "非法场次",
        "category_snapshot": CourseTemplate.Category.SMALL_GROUP,
        "trainer": trainer,
        "starts_at": existing.ends_at + timedelta(hours=1),
        "ends_at": existing.ends_at + timedelta(hours=2),
        "capacity": 2,
        "creation_mode": CourseSchedule.CreationMode.SINGLE,
        "status": CourseSchedule.Status.DRAFT,
        field: value,
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        CourseSchedule.objects.create(**values)


def test_non_cancelled_schedule_rejects_cancellation_metadata():
    _, _, admin, trainer, _, _, _, existing = v2_fixture()

    with pytest.raises(IntegrityError), transaction.atomic():
        CourseSchedule.objects.create(
            company=existing.company,
            store=existing.store,
            room=existing.room,
            course_template=existing.course_template,
            course_name_snapshot="错误取消字段",
            category_snapshot=CourseTemplate.Category.SMALL_GROUP,
            trainer=trainer,
            starts_at=existing.ends_at + timedelta(hours=1),
            ends_at=existing.ends_at + timedelta(hours=2),
            capacity=2,
            status=CourseSchedule.Status.PUBLISHED,
            cancelled_at=timezone.now(),
            cancelled_by=admin,
            cancellation_reason="状态仍为已发布",
        )
