from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.companies.models import Company, Room, Store
from apps.courses.models import CourseBooking, CourseSchedule, CourseTemplate
from core.constants import UserRole


pytestmark = pytest.mark.django_db


def _course(company, name='Secure Course', difficulty='beginner'):
    return CourseTemplate.objects.create(
        company=company,
        name=name,
        category='group',
        duration_minutes=60,
        max_capacity=10,
        difficulty=difficulty,
        description='Schedule hardening',
        status='active',
    )


def _room(store, name='Secure Room'):
    return Room.objects.create(
        store=store,
        name=name,
        capacity=10,
        facilities={},
    )


def _schedule(company, store, room, course, trainer, *, days=7):
    return CourseSchedule.objects.create(
        company=company,
        store=store,
        room=room,
        course_template=course,
        trainer=trainer,
        course_date=timezone.localdate() + timedelta(days=days),
        start_time=time(10),
        end_time=time(11),
        capacity=5,
        booking_deadline=timezone.now() + timedelta(days=days - 1),
        schedule_mode='single',
        status='published',
    )


def _second_tenant():
    today = timezone.localdate()
    company = Company.objects.create(
        name='Schedule Tenant B',
        contact_person='Tenant B',
        contact_phone='13950000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    store = Store.objects.create(
        company=company,
        name='Schedule Store B',
        address='Tenant B Road',
        phone='021-50000000',
        business_hours='08:00-22:00',
    )
    trainer = User.objects.create_user(
        phone='13950000001',
        password='TestPass123!',
        name='Trainer Tenant B',
        role=UserRole.TRAINER,
        company=company,
        store=store,
    )
    return company, store, _room(store, 'Room B'), _course(
        company,
        'Tenant B Course',
    ), trainer


def test_schedule_patch_rejects_cross_tenant_relations(
    api_client,
    company_admin_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    schedule = _schedule(
        test_company,
        test_store,
        room,
        _course(test_company),
        trainer_user,
    )
    _, _, _, _, trainer_b = _second_tenant()
    api_client.force_authenticate(company_admin_user)

    response = api_client.patch(
        f'/api/schedules/{schedule.id}/',
        {'trainer': trainer_b.id},
        format='json',
    )

    assert response.status_code == 400
    schedule.refresh_from_db()
    assert schedule.trainer_id == trainer_user.id


def test_schedule_create_rejects_cross_tenant_trainer(
    api_client,
    company_admin_user,
    test_company,
    test_store,
):
    room = _room(test_store)
    course = _course(test_company)
    _, _, _, _, trainer_b = _second_tenant()
    api_client.force_authenticate(company_admin_user)

    response = api_client.post(
        '/api/schedules/',
        {
            'store': test_store.id,
            'room': room.id,
            'course_template': course.id,
            'trainer': trainer_b.id,
            'course_date': str(timezone.localdate() + timedelta(days=6)),
            'start_time': '16:00:00',
            'end_time': '17:00:00',
            'capacity': 5,
            'schedule_mode': 'single',
            'status': 'published',
        },
        format='json',
    )

    assert response.status_code == 400
    assert not CourseSchedule.objects.filter(
        course_template=course,
        trainer=trainer_b,
    ).exists()


def test_schedule_capacity_cannot_drop_below_active_bookings(
    api_client,
    company_admin_user,
    student_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    schedule = _schedule(
        test_company,
        test_store,
        room,
        _course(test_company),
        trainer_user,
    )
    CourseBooking.objects.create(
        company=test_company,
        schedule=schedule,
        student=student_user,
        status='booked',
    )
    api_client.force_authenticate(company_admin_user)

    response = api_client.patch(
        f'/api/schedules/{schedule.id}/',
        {'capacity': 0},
        format='json',
    )

    assert response.status_code == 400
    assert 'capacity' in response.data['errors']


def test_superadmin_schedule_create_derives_company_from_resources(
    api_client,
    superadmin_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    course = _course(test_company)
    api_client.force_authenticate(superadmin_user)

    response = api_client.post(
        '/api/schedules/',
        {
            'store': test_store.id,
            'room': room.id,
            'course_template': course.id,
            'trainer': trainer_user.id,
            'course_date': str(timezone.localdate() + timedelta(days=5)),
            'start_time': '14:00:00',
            'end_time': '15:00:00',
            'capacity': 5,
            'schedule_mode': 'single',
            'status': 'published',
        },
        format='json',
    )

    assert response.status_code == 201
    created = CourseSchedule.objects.get(pk=response.data['data']['id'])
    assert created.company_id == test_company.id


def test_superadmin_course_template_create_requires_explicit_company(
    api_client,
    superadmin_user,
    test_company,
):
    api_client.force_authenticate(superadmin_user)
    payload = {
        'name': 'Superadmin Scoped Course',
        'category': 'private',
        'duration_minutes': 60,
        'max_capacity': 1,
        'difficulty': 'beginner',
        'description': '',
        'status': 'active',
    }

    missing_company = api_client.post(
        '/api/course-templates/',
        payload,
        format='json',
    )
    payload['company_id'] = test_company.id
    created = api_client.post(
        '/api/course-templates/',
        payload,
        format='json',
    )

    assert missing_company.status_code == 400
    assert created.status_code == 201
    assert created.data['data']['company'] == test_company.id


def test_overlapping_room_schedule_is_blocked(
    api_client,
    company_admin_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    course = _course(test_company)
    existing = _schedule(
        test_company,
        test_store,
        room,
        course,
        trainer_user,
        days=8,
    )
    api_client.force_authenticate(company_admin_user)

    response = api_client.post(
        '/api/schedules/',
        {
            'store': test_store.id,
            'room': room.id,
            'course_template': course.id,
            'trainer': trainer_user.id,
            'course_date': str(existing.course_date),
            'start_time': '10:30:00',
            'end_time': '11:30:00',
            'capacity': 5,
            'schedule_mode': 'single',
            'status': 'published',
        },
        format='json',
    )

    assert response.status_code == 409
    assert CourseSchedule.objects.filter(
        room=room,
        course_date=existing.course_date,
    ).count() == 1


def test_overlapping_trainer_schedule_is_blocked(
    api_client,
    company_admin_user,
    test_company,
    test_store,
    trainer_user,
):
    room_a = _room(test_store, 'Room A')
    room_b = _room(test_store, 'Room B')
    course = _course(test_company)
    existing = _schedule(
        test_company,
        test_store,
        room_a,
        course,
        trainer_user,
        days=8,
    )
    api_client.force_authenticate(company_admin_user)

    response = api_client.post(
        '/api/schedules/',
        {
            'store': test_store.id,
            'room': room_b.id,
            'course_template': course.id,
            'trainer': trainer_user.id,
            'course_date': str(existing.course_date),
            'start_time': '10:30:00',
            'end_time': '11:30:00',
            'capacity': 5,
            'schedule_mode': 'single',
            'status': 'published',
        },
        format='json',
    )

    assert response.status_code == 409


def test_adjacent_schedules_are_allowed(
    api_client,
    company_admin_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    course = _course(test_company)
    existing = _schedule(
        test_company,
        test_store,
        room,
        course,
        trainer_user,
        days=8,
    )
    api_client.force_authenticate(company_admin_user)

    response = api_client.post(
        '/api/schedules/',
        {
            'store': test_store.id,
            'room': room.id,
            'course_template': course.id,
            'trainer': trainer_user.id,
            'course_date': str(existing.course_date),
            'start_time': '11:00:00',
            'end_time': '12:00:00',
            'capacity': 5,
            'schedule_mode': 'single',
            'status': 'published',
        },
        format='json',
    )

    assert response.status_code == 201


def test_company_admin_cannot_filter_other_tenant_schedules(
    api_client,
    company_admin_user,
):
    _, store_b, _, _, _ = _second_tenant()
    api_client.force_authenticate(company_admin_user)

    response = api_client.get(f'/api/schedules/?store_id={store_b.id}')

    assert response.status_code in {200, 403}
    if response.status_code == 200:
        assert response.data['data']['total'] == 0


def test_schedule_discovery_and_booking_filters_are_validated(
    api_client,
    student_user,
    test_company,
    test_store,
    trainer_user,
):
    room = _room(test_store)
    schedule = _schedule(
        test_company,
        test_store,
        room,
        _course(test_company, name='Mobility Flow', difficulty='advanced'),
        trainer_user,
    )
    api_client.force_authenticate(student_user)

    schedules = api_client.get(
        '/api/schedules/?search=Mobility&difficulty=advanced'
    )
    CourseBooking.objects.create(
        company=test_company,
        schedule=schedule,
        student=student_user,
        status='booked',
    )
    bookings = api_client.get(
        f'/api/bookings/?schedule_id={schedule.id}&status=booked'
    )
    invalid = api_client.get('/api/bookings/?date_from=not-a-date')

    assert schedules.status_code == 200
    assert schedules.data['data']['total'] == 1
    assert bookings.status_code == 200
    assert bookings.data['data']['total'] == 1
    assert invalid.status_code == 400
