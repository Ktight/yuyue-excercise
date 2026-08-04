from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.companies.models import Company, Room, Store
from apps.courses.models import CourseBooking, CourseSchedule, CourseTemplate
from apps.feedback.models import StudentFeedback
from apps.members.models import BodyAssessment, StudentProfile
from apps.training.models import ClassMedia, ClassRecord, TrainingPlan
from core.constants import MemberCardType, UserRole


pytestmark = pytest.mark.django_db


@pytest.fixture
def student_data(test_company, test_store, trainer_user, student_user):
    today = timezone.localdate()
    room = Room.objects.create(
        store=test_store,
        name='Student Room',
        capacity=8,
        facilities={},
    )
    course = CourseTemplate.objects.create(
        company=test_company,
        name='Student Course',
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
        course_template=course,
        trainer=trainer_user,
        course_date=today + timedelta(days=1),
        start_time=time(10),
        end_time=time(11),
        capacity=8,
        status='published',
    )
    CourseBooking.objects.create(
        company=test_company,
        schedule=schedule,
        student=student_user,
        status='booked',
    )
    profile = student_user.student_profile
    plan = TrainingPlan.objects.create(
        company=test_company,
        student=profile,
        trainer=trainer_user,
        title='Student Plan',
        start_date=today - timedelta(days=7),
        end_date=today + timedelta(days=20),
        target_frequency_per_week=2,
        goal_description='Student-visible goal',
        focus_tags=['balance'],
        status='active',
    )
    record = ClassRecord.objects.create(
        company=test_company,
        student=student_user,
        trainer=trainer_user,
        store=test_store,
        plan=plan,
        class_date=today,
        theme='Balance',
        session_number=1,
        pose_sequence={
            'main': [
                {'name': 'Tree', 'duration': 5, 'notes': 'Use support'}
            ]
        },
        trainer_notes='INTERNAL: do not expose',
        homework='Practice safely',
        completion_rating=4,
        improvement_tags=['stability'],
        next_focus='breathing',
        status='completed',
    )
    ClassMedia.objects.create(
        class_record=record,
        media_type='image',
        file_url='https://example.com/student.jpg',
        thumbnail_url='https://example.com/student-thumb.jpg',
        caption='Pose',
    )
    StudentFeedback.objects.create(
        company=test_company,
        class_record=record,
        student=student_user,
        feeling='moderate',
    )
    BodyAssessment.objects.create(
        student=profile,
        assess_date=today,
        weight=55.5,
        flexibility_score=8,
        notes='private assessment note',
    )
    return {'record': record, 'plan': plan, 'schedule': schedule}


def test_student_projection_matches_frontend_and_redacts_private_fields(
    api_client,
    student_user,
    student_data,
):
    api_client.force_authenticate(student_user)

    home = api_client.get('/api/student/home/')
    history = api_client.get('/api/student/class-records/')
    detail = api_client.get(
        f"/api/student/class-records/{student_data['record'].id}/"
    )
    plans = api_client.get('/api/student/training-plans/')
    profile = api_client.get('/api/student/profile/')

    assert [response.status_code for response in (
        home, history, detail, plans, profile
    )] == [200, 200, 200, 200, 200]
    assert home.data['data']['next_class']['schedule_id'] == student_data['schedule'].id
    assert history.data['data']['total'] == 1
    assert history.data['data']['items'][0]['has_feedback'] is True
    assert detail.data['data']['trainer_notes'] == ''
    assert detail.data['data']['poses'][0]['duration_minutes'] == 5
    assert plans.data['data']['items'][0]['completed_sessions_count'] == 1
    archive = profile.data['data']
    assert archive['latest_assessment']['body_fat_percentage'] is None
    serialized = str(archive)
    assert 'private assessment note' not in serialized
    assert 'health_notes' not in archive
    assert 'injury_history' not in archive
    assert 'contraindications' not in archive


def test_student_cannot_read_draft_or_another_students_objects(
    api_client,
    test_company,
    test_store,
    trainer_user,
    student_user,
    student_data,
):
    other = User.objects.create_user(
        phone='13910000111',
        password='TestPass123!',
        name='Other Student',
        role=UserRole.STUDENT,
        company=test_company,
        store=test_store,
    )
    other_profile = StudentProfile.objects.create(
        company=test_company,
        user=other,
        home_store=test_store,
        primary_trainer=trainer_user,
        gender='female',
        emergency_contact='13910000112',
        member_card_type=MemberCardType.COUNT,
        member_card_start=timezone.localdate(),
        member_card_expire=timezone.localdate() + timedelta(days=30),
        member_card_balance=5,
        health_notes='',
        injury_history='',
        contraindications='',
        training_goal='Other',
        preferred_style='Private',
    )
    other_plan = TrainingPlan.objects.create(
        company=test_company,
        student=other_profile,
        trainer=trainer_user,
        title='Other Plan',
        start_date=timezone.localdate(),
        end_date=timezone.localdate() + timedelta(days=7),
        goal_description='Other',
        status='active',
    )
    draft = ClassRecord.objects.create(
        company=test_company,
        student=student_user,
        trainer=trainer_user,
        store=test_store,
        class_date=timezone.localdate(),
        theme='Draft',
        trainer_notes='secret',
        status='draft',
    )
    api_client.force_authenticate(student_user)

    assert api_client.get(
        f'/api/student/class-records/{draft.id}/'
    ).status_code == 404
    assert api_client.get(
        f'/api/student/training-plans/{other_plan.id}/'
    ).status_code == 404


def test_student_filters_dates_and_non_student_is_forbidden(
    api_client,
    trainer_user,
    student_user,
    student_data,
):
    api_client.force_authenticate(student_user)
    invalid = api_client.get(
        '/api/student/class-records/?date_from=2026-07-20&date_to=2026-07-01'
    )
    assert invalid.status_code == 400

    api_client.force_authenticate(trainer_user)
    assert api_client.get('/api/student/profile/').status_code == 403
