"""Service-level cross-tenant integrity coverage."""

from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.attendance.models import Attendance
from apps.companies.models import Company, Room, Store
from apps.courses.models import CourseBooking, CourseSchedule, CourseTemplate
from apps.members.models import StudentProfile
from apps.training.services import create_class_record_from_attendance
from core.constants import AttendanceStatus, MemberCardType, UserRole
from core.tenant_integrity import TenantIntegrityError


pytestmark = pytest.mark.django_db

POSE = {
    'warmup': [{'name': 'A', 'duration': 1}],
    'main': [{'name': 'B', 'duration': 1}],
    'cooldown': [{'name': 'C', 'duration': 1}],
}


def test_class_record_service_rejects_cross_tenant_attendance_graph(
    test_company,
    test_store,
    trainer_user,
    student_user,
):
    today = timezone.localdate()
    other = Company.objects.create(
        name='Integrity Tenant B',
        contact_person='B',
        contact_phone='13971000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    other_store = Store.objects.create(
        company=other,
        name='Store B',
        address='B',
        phone='021-71000000',
        business_hours='08:00-22:00',
    )
    other_student = User.objects.create_user(
        phone='13971000001',
        password='TestPass123!',
        name='Other Student',
        role=UserRole.STUDENT,
        company=other,
        store=other_store,
    )
    StudentProfile.objects.create(
        user=other_student,
        company=other,
        home_store=other_store,
        primary_trainer=None,
        gender='female',
        emergency_contact='13971000002',
        member_card_type=MemberCardType.COUNT,
        member_card_start=today,
        member_card_expire=today + timedelta(days=30),
        member_card_balance=3,
        member_card_active=True,
        health_notes='',
        injury_history='',
        contraindications='',
        training_goal='x',
        preferred_style='y',
    )

    room = Room.objects.create(
        store=test_store,
        name='Integrity Room',
        capacity=8,
        facilities={},
    )
    template = CourseTemplate.objects.create(
        company=test_company,
        name='Integrity Course',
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
        course_date=today,
        start_time=time(10),
        end_time=time(11),
        capacity=8,
        schedule_mode='single',
        status='completed',
    )
    booking = CourseBooking.objects.create(
        company=test_company,
        schedule=schedule,
        student=student_user,
        status='booked',
    )
    # Intentionally corrupt the attendance graph: company A row, student B.
    attendance = Attendance.objects.create(
        company=test_company,
        booking=booking,
        schedule=schedule,
        student=other_student,
        check_in_time=timezone.now(),
        status=AttendanceStatus.PRESENT,
        checked_by=trainer_user,
    )

    with pytest.raises(TenantIntegrityError):
        create_class_record_from_attendance(
            attendance.id,
            {
                'theme': 'Cross tenant',
                'pose_sequence': POSE,
                'completion_rating': 4,
            },
        )
