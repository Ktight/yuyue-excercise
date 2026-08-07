from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.companies.models import Room
from apps.courses.models import CourseSchedule, CourseTemplate
from apps.courses.services import cancel_booking
from core.constants import AttendanceStatus, UserRole


pytestmark = pytest.mark.django_db


POSE_SEQUENCE = {
    'warmup': [{'name': '呼吸', 'duration': 5}],
    'main': [{'name': '战士二式', 'duration': 15}],
    'cooldown': [{'name': '休息术', 'duration': 5}],
}


@pytest.fixture
def workflow_schedule(test_company, test_store, trainer_user, settings):
    settings.ATTENDANCE_CHECK_IN_EARLY_MINUTES = 24 * 60
    room = Room.objects.create(
        store=test_store,
        name='Workflow Room',
        capacity=8,
        facilities={},
    )
    template = CourseTemplate.objects.create(
        company=test_company,
        name='Workflow Course',
        category='group',
        duration_minutes=60,
        max_capacity=8,
        difficulty='beginner',
        description='Attendance workflow test',
        status='active',
    )
    return CourseSchedule.objects.create(
        company=test_company,
        store=test_store,
        room=room,
        course_template=template,
        trainer=trainer_user,
        course_date=timezone.localdate() + timedelta(days=1),
        start_time=time(0, 1),
        end_time=time(23, 59),
        capacity=8,
        schedule_mode='single',
        status='published',
    )


def _book(api_client, student, schedule):
    api_client.force_authenticate(student)
    response = api_client.post(
        '/api/bookings/',
        {'schedule_id': schedule.id},
        format='json',
    )
    assert response.status_code == 201
    return response


def test_full_student_trainer_record_feedback_workflow(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
    test_company,
    test_store,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    assert attendance.status == AttendanceStatus.PENDING

    checked_in = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )
    assert checked_in.status_code == 200
    assert checked_in.data['data']['status'] == AttendanceStatus.CHECKED_IN
    assert checked_in.data['data']['confirmed_at'] is None

    replay = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )
    assert replay.status_code == 409
    assert replay.data['code'] == 'ATTENDANCE_ALREADY_ACTIONED'

    other_trainer = User.objects.create_user(
        phone='13961000001',
        password='TestPass123!',
        name='Other Trainer',
        role=UserRole.TRAINER,
        company=test_company,
        store=test_store,
    )
    api_client.force_authenticate(other_trainer)
    hidden = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
    )
    assert hidden.status_code == 404

    api_client.force_authenticate(trainer_user)
    confirmed = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
    )
    assert confirmed.status_code == 200
    assert confirmed.data['data']['status'] == AttendanceStatus.PRESENT
    assert confirmed.data['data']['confirmed_by'] == trainer_user.id
    assert confirmed.data['data']['confirmed_at'] is not None

    confirmed_again = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.LATE},
        format='json',
    )
    assert confirmed_again.status_code == 409
    assert confirmed_again.data['code'] == 'ATTENDANCE_ALREADY_CONFIRMED'

    record = api_client.post(
        '/api/class-records/',
        {
            'attendance_id': attendance.id,
            'theme': '核心稳定',
            'pose_sequence': POSE_SEQUENCE,
            'trainer_notes': '状态稳定',
            'homework': '每日练习呼吸',
            'completion_rating': 4,
            'improvement_tags': ['alignment'],
            'next_focus': 'balance',
        },
        format='json',
    )
    assert record.status_code == 201
    assert record.data['data']['status'] == 'draft'

    completed = api_client.post(
        f"/api/class-records/{record.data['data']['id']}/complete/",
        {},
        format='json',
    )
    assert completed.status_code == 200
    assert completed.data['data']['status'] == 'completed'

    api_client.force_authenticate(student_user)
    feedback = api_client.post(
        '/api/feedback/',
        {
            'class_record': record.data['data']['id'],
            'feeling': 'moderate',
            'improvement_note': '平衡需要继续练习',
            'comment': '课堂节奏合适',
        },
        format='json',
    )
    assert feedback.status_code == 201
    duplicate = api_client.post(
        '/api/feedback/',
        {
            'class_record': record.data['data']['id'],
            'feeling': 'easy',
        },
        format='json',
    )
    assert duplicate.status_code == 409
    assert duplicate.data['code'] == 'FEEDBACK_ALREADY_EXISTS'


def test_confirmation_rules_require_student_action_or_absence_reason(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )

    api_client.force_authenticate(trainer_user)
    present_without_check_in = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
    )
    assert present_without_check_in.status_code == 409
    assert (
        present_without_check_in.data['code']
        == 'ATTENDANCE_STUDENT_CHECK_IN_REQUIRED'
    )

    missing_reason = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.ABSENT},
        format='json',
    )
    assert missing_reason.status_code == 400
    assert missing_reason.data['errors']['note']

    absent = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.ABSENT, 'note': '学员未到场'},
        format='json',
    )
    assert absent.status_code == 200
    assert absent.data['data']['status'] == AttendanceStatus.ABSENT
    assert absent.data['data']['confirmation_note'] == '学员未到场'


def test_only_student_can_start_check_in(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    api_client.force_authenticate(trainer_user)
    response = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )
    assert response.status_code == 403
    attendance.refresh_from_db()
    assert attendance.status == AttendanceStatus.PENDING


def test_cancelled_booking_cannot_be_checked_in_or_confirmed(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
    test_company,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    booking_id = booking_response.data['data']['id']
    attendance = Attendance.objects.get(booking_id=booking_id)
    cancel_booking(
        booking_id,
        test_company.id,
        student_id=student_user.id,
    )

    hidden_from_student = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )
    assert hidden_from_student.status_code == 404

    api_client.force_authenticate(trainer_user)
    hidden_from_trainer = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.ABSENT, 'note': '预约已取消'},
        format='json',
    )
    assert hidden_from_trainer.status_code == 404


def test_check_in_idempotency_key_replays_same_response(
    api_client,
    workflow_schedule,
    student_user,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    headers = {'HTTP_IDEMPOTENCY_KEY': 'checkin-once-001'}

    first = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
        **headers,
    )
    second = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
        **headers,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.data == second.data
    attendance.refresh_from_db()
    assert attendance.status == AttendanceStatus.CHECKED_IN


def test_other_company_student_cannot_check_in_attendance(
    api_client,
    workflow_schedule,
    student_user,
    test_company,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    today = timezone.localdate()
    other_company = type(test_company).objects.create(
        name='Other Attendance Company',
        contact_person='Other Admin',
        contact_phone='13980000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    other_student = User.objects.create_user(
        phone='13980000001',
        password='TestPass123!',
        name='Other Attendance Student',
        role=UserRole.STUDENT,
        company=other_company,
    )

    api_client.force_authenticate(other_student)
    response = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )

    assert response.status_code == 404
    attendance.refresh_from_db()
    assert attendance.status == AttendanceStatus.PENDING


def test_other_company_trainer_cannot_confirm_attendance(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
    test_company,
    test_store,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    api_client.force_authenticate(student_user)
    checked_in = api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    )
    assert checked_in.status_code == 200

    today = timezone.localdate()
    other_company = type(test_company).objects.create(
        name='Other Confirm Company',
        contact_person='Other Admin',
        contact_phone='13981000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    other_store = type(test_store).objects.create(
        company=other_company,
        name='Other Confirm Store',
        address='Other Road',
        phone='021-81000000',
        business_hours='08:00-22:00',
    )
    other_trainer = User.objects.create_user(
        phone='13981000001',
        password='TestPass123!',
        name='Other Confirm Trainer',
        role=UserRole.TRAINER,
        company=other_company,
        store=other_store,
    )

    api_client.force_authenticate(other_trainer)
    response = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
    )
    assert response.status_code == 404
    attendance.refresh_from_db()
    assert attendance.status == AttendanceStatus.CHECKED_IN
    assert attendance.confirmed_by_id is None


def test_attendance_confirm_idempotency_key_replays_success(
    api_client,
    workflow_schedule,
    student_user,
    trainer_user,
):
    booking_response = _book(api_client, student_user, workflow_schedule)
    attendance = Attendance.objects.get(
        booking_id=booking_response.data['data']['id']
    )
    api_client.force_authenticate(student_user)
    assert api_client.post(
        f'/api/attendances/{attendance.id}/check-in/',
        {},
        format='json',
    ).status_code == 200

    api_client.force_authenticate(trainer_user)
    headers = {'HTTP_IDEMPOTENCY_KEY': 'confirm-attendance-replay-1'}
    first = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
        **headers,
    )
    second = api_client.post(
        f'/api/attendances/{attendance.id}/confirm/',
        {'status': AttendanceStatus.PRESENT},
        format='json',
        **headers,
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.data == second.data
