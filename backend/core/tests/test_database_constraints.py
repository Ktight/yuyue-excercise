from datetime import date, time, timedelta

import pytest
from django.db import IntegrityError, connection, transaction

from apps.companies.models import Room
from apps.courses.models import CourseSchedule, CourseTemplate
from apps.members.models import BodyAssessment
from apps.training.models import ClassRecord, TrainingPlan


pytestmark = pytest.mark.django_db


def assert_update_rejected(queryset, **updates):
    with pytest.raises(IntegrityError), transaction.atomic():
        queryset.update(**updates)


def test_company_room_and_membership_constraints(
    test_company,
    test_store,
    student_user,
):
    assert_update_rejected(
        type(test_company).objects.filter(pk=test_company.pk),
        contract_end=test_company.contract_start - timedelta(days=1),
    )

    room = Room.objects.create(
        store=test_store,
        name='Constraint Room',
        capacity=8,
        facilities={},
    )
    assert_update_rejected(Room.objects.filter(pk=room.pk), capacity=0)

    profile = student_user.student_profile
    assert_update_rejected(
        type(profile).objects.filter(pk=profile.pk),
        member_card_balance=-1,
    )
    assert_update_rejected(
        type(profile).objects.filter(pk=profile.pk),
        member_card_start=date(2026, 2, 1),
        member_card_expire=date(2026, 1, 31),
    )


def test_assessment_score_and_measurement_constraints(student_user):
    assessment = BodyAssessment.objects.create(
        student=student_user.student_profile,
        assess_date=date(2026, 1, 1),
        height=165,
        weight=55,
        flexibility_score=5,
        core_strength_score=5,
    )
    queryset = BodyAssessment.objects.filter(pk=assessment.pk)

    for updates in (
        {'height': 0},
        {'weight': -1},
        {'flexibility_score': 11},
        {'core_strength_score': 0},
    ):
        assert_update_rejected(queryset, **updates)


def test_course_template_and_schedule_constraints(
    test_company,
    test_store,
    trainer_user,
):
    room = Room.objects.create(
        store=test_store,
        name='Schedule Constraint Room',
        capacity=8,
        facilities={},
    )
    template = CourseTemplate.objects.create(
        company=test_company,
        name='Constraint Course',
        category='group',
        duration_minutes=60,
        max_capacity=8,
        difficulty='beginner',
        status='active',
    )
    template_queryset = CourseTemplate.objects.filter(pk=template.pk)
    assert_update_rejected(template_queryset, duration_minutes=0)
    assert_update_rejected(template_queryset, duration_minutes=1441)
    assert_update_rejected(template_queryset, max_capacity=0)

    schedule = CourseSchedule.objects.create(
        company=test_company,
        store=test_store,
        room=room,
        course_template=template,
        trainer=trainer_user,
        course_date=date(2026, 2, 1),
        start_time=time(10, 0),
        end_time=time(11, 0),
        capacity=8,
        schedule_mode='single',
        status='published',
    )
    schedule_queryset = CourseSchedule.objects.filter(pk=schedule.pk)
    assert_update_rejected(schedule_queryset, capacity=0)
    assert_update_rejected(schedule_queryset, end_time=time(10, 0))


@pytest.mark.skipif(
    connection.vendor != 'postgresql',
    reason='PostgreSQL exclusion constraints are required.',
)
def test_published_schedule_overlap_is_rejected(
    test_company,
    test_store,
    trainer_user,
):
    room = Room.objects.create(
        store=test_store,
        name='Overlap Room',
        capacity=8,
        facilities={},
    )
    template = CourseTemplate.objects.create(
        company=test_company,
        name='Overlap Course',
        category='group',
        duration_minutes=60,
        max_capacity=8,
        difficulty='beginner',
        status='active',
    )
    CourseSchedule.objects.create(
        company=test_company,
        store=test_store,
        room=room,
        course_template=template,
        trainer=trainer_user,
        course_date=date(2026, 3, 1),
        start_time=time(10, 0),
        end_time=time(11, 0),
        capacity=8,
        schedule_mode='single',
        status='published',
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        CourseSchedule.objects.create(
            company=test_company,
            store=test_store,
            room=room,
            course_template=template,
            trainer=trainer_user,
            course_date=date(2026, 3, 1),
            start_time=time(10, 30),
            end_time=time(11, 30),
            capacity=8,
            schedule_mode='single',
            status='published',
        )


def test_training_plan_and_class_record_constraints(
    test_company,
    test_store,
    trainer_user,
    student_user,
):
    plan = TrainingPlan.objects.create(
        company=test_company,
        student=student_user.student_profile,
        trainer=trainer_user,
        title='Constraint Plan',
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 1),
        target_frequency_per_week=2,
        goal_description='Validate database constraints',
        status='active',
    )
    plan_queryset = TrainingPlan.objects.filter(pk=plan.pk)
    assert_update_rejected(plan_queryset, end_date=date(2025, 12, 31))
    assert_update_rejected(plan_queryset, target_frequency_per_week=0)

    record = ClassRecord.objects.create(
        company=test_company,
        student=student_user,
        trainer=trainer_user,
        store=test_store,
        class_date=date(2026, 1, 2),
        theme='Constraint class',
        session_number=1,
        pose_sequence={},
        completion_rating=5,
        status='completed',
    )
    record_queryset = ClassRecord.objects.filter(pk=record.pk)
    assert_update_rejected(record_queryset, session_number=0)
    assert_update_rejected(record_queryset, completion_rating=6)


@pytest.mark.skipif(
    connection.vendor != 'postgresql',
    reason='Composite tenant FKs are enforced on PostgreSQL only.',
)
def test_booking_rejects_cross_tenant_schedule_company(
    test_company,
    test_store,
    trainer_user,
    student_user,
):
    from datetime import timedelta

    from apps.accounts.models import User
    from apps.companies.models import Company, Store
    from apps.courses.models import CourseBooking
    from core.constants import UserRole

    today = date.today()
    other = Company.objects.create(
        name='FK Tenant B',
        contact_person='B',
        contact_phone='13970000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    other_store = Store.objects.create(
        company=other,
        name='FK Store B',
        address='B',
        phone='021-70000000',
        business_hours='08:00-22:00',
    )
    other_trainer = User.objects.create_user(
        phone='13970000001',
        password='TestPass123!',
        name='FK Trainer B',
        role=UserRole.TRAINER,
        company=other,
        store=other_store,
    )
    room = Room.objects.create(
        store=test_store,
        name='FK Room',
        capacity=8,
        facilities={},
    )
    template = CourseTemplate.objects.create(
        company=test_company,
        name='FK Course',
        category='group',
        duration_minutes=60,
        max_capacity=8,
        difficulty='beginner',
        status='active',
    )
    schedule = CourseSchedule.objects.create(
        company=test_company,
        store=test_store,
        room=room,
        course_template=template,
        trainer=trainer_user,
        course_date=today + timedelta(days=3),
        start_time=time(10),
        end_time=time(11),
        capacity=8,
        schedule_mode='single',
        status='published',
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        CourseBooking.objects.create(
            company=other,
            schedule=schedule,
            student=student_user,
            status='booked',
        )
    # silence unused fixture when other_trainer only establishes tenant B
    assert other_trainer.company_id == other.id
