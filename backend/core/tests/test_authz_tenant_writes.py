"""Cross-tenant write negatives for deferred AUTHZ-MATRIX operations."""

from datetime import time, timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.models import ReminderState
from apps.companies.models import Company, Room, Store
from apps.courses.models import CourseBooking, CourseSchedule, CourseTemplate
from apps.members.models import StudentProfile
from apps.training.models import (
    ClassMedia,
    ClassRecord,
    ClassTemplate,
    TrainingPlan,
    UploadedMediaAsset,
)
from core.constants import MemberCardType, UserRole


pytestmark = pytest.mark.django_db


def _other_company(seed='9000'):
    today = timezone.localdate()
    company = Company.objects.create(
        name=f'Authz Tenant {seed}',
        contact_person='Other',
        contact_phone=f'139{seed}0000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    store = Store.objects.create(
        company=company,
        name=f'Store {seed}',
        address='Other Road',
        phone=f'021-{seed}0000',
        business_hours='08:00-22:00',
    )
    return company, store


def _user(phone, role, company, store=None):
    return User.objects.create_user(
        phone=phone,
        password='TestPass123!',
        name=phone,
        role=role,
        company=company,
        store=store,
    )


def _room(store, name='Authz Room'):
    return Room.objects.create(store=store, name=name, capacity=8, facilities={})


def _template(company, name='Authz Course'):
    return CourseTemplate.objects.create(
        company=company,
        name=name,
        category='group',
        duration_minutes=60,
        max_capacity=8,
        difficulty='beginner',
        status='active',
    )


def _schedule(company, store, room, template, trainer, *, days=5):
    return CourseSchedule.objects.create(
        company=company,
        store=store,
        room=room,
        course_template=template,
        trainer=trainer,
        course_date=timezone.localdate() + timedelta(days=days),
        start_time=time(10),
        end_time=time(11),
        capacity=8,
        booking_deadline=timezone.now() + timedelta(days=days - 1),
        schedule_mode='single',
        status='published',
    )


def _profile(user, company, store, trainer=None):
    today = timezone.localdate()
    return StudentProfile.objects.create(
        user=user,
        company=company,
        home_store=store,
        primary_trainer=trainer,
        gender='female',
        emergency_contact='13900000000',
        member_card_type=MemberCardType.COUNT,
        member_card_start=today,
        member_card_expire=today + timedelta(days=30),
        member_card_balance=5,
        member_card_active=True,
        health_notes='',
        injury_history='',
        contraindications='',
        training_goal='x',
        preferred_style='y',
    )


def test_cancel_booking_cross_tenant_is_hidden(
    api_client,
    test_company,
    test_store,
    trainer_user,
    student_user,
):
    room = _room(test_store)
    schedule = _schedule(
        test_company,
        test_store,
        room,
        _template(test_company),
        trainer_user,
    )
    booking = CourseBooking.objects.create(
        company=test_company,
        schedule=schedule,
        student=student_user,
        status='booked',
    )
    other, other_store = _other_company('9101')
    other_student = _user('13991010001', UserRole.STUDENT, other, other_store)

    api_client.force_authenticate(other_student)
    cancel = api_client.delete(f'/api/bookings/{booking.id}/cancel/')
    alias = api_client.delete(
        f'/api/schedules/{schedule.id}/bookings/{booking.id}/'
    )

    assert cancel.status_code == 404
    assert alias.status_code == 404
    booking.refresh_from_db()
    assert booking.status == 'booked'


def test_delete_schedule_cross_tenant_is_hidden(
    api_client,
    company_admin_user,
    test_company,
    test_store,
    trainer_user,
):
    other, other_store = _other_company('9102')
    other_trainer = _user('13991020001', UserRole.TRAINER, other, other_store)
    foreign = _schedule(
        other,
        other_store,
        _room(other_store, 'Foreign'),
        _template(other, 'Foreign Course'),
        other_trainer,
        days=6,
    )

    api_client.force_authenticate(company_admin_user)
    response = api_client.delete(f'/api/schedules/{foreign.id}/')

    assert response.status_code == 404
    assert CourseSchedule.objects.filter(pk=foreign.id).exists()
    assert trainer_user.company_id == test_company.id


def test_course_template_write_cross_tenant(
    api_client,
    company_admin_user,
    test_company,
):
    other, _ = _other_company('9103')
    foreign = _template(other, 'Foreign Template')

    api_client.force_authenticate(company_admin_user)
    created = api_client.post(
        '/api/course-templates/',
        {
            'company_id': other.id,
            'name': 'Should Fail',
            'category': 'group',
            'duration_minutes': 60,
            'max_capacity': 8,
            'difficulty': 'beginner',
            'status': 'active',
        },
        format='json',
    )
    patched = api_client.patch(
        f'/api/course-templates/{foreign.id}/',
        {'name': 'Hacked'},
        format='json',
    )
    deleted = api_client.delete(f'/api/course-templates/{foreign.id}/')

    assert created.status_code == 400
    assert patched.status_code == 404
    assert deleted.status_code == 404
    foreign.refresh_from_db()
    assert foreign.name == 'Foreign Template'
    assert test_company.id != other.id


def test_store_and_room_write_cross_tenant(
    api_client,
    company_admin_user,
    test_company,
    test_store,
):
    other, other_store = _other_company('9104')
    other_room = _room(other_store, 'Other Room')

    api_client.force_authenticate(company_admin_user)
    create_store = api_client.post(
        '/api/stores/',
        {
            'company': other.id,
            'name': 'Injected Store',
            'address': 'X',
            'phone': '021-11111111',
            'business_hours': '09:00-18:00',
        },
        format='json',
    )
    delete_store = api_client.delete(f'/api/stores/{other_store.id}/')
    update_room = api_client.patch(
        f'/api/rooms/{other_room.id}/',
        {'name': 'Hacked Room'},
        format='json',
    )
    delete_room = api_client.delete(f'/api/rooms/{other_room.id}/')

    assert create_store.status_code == 400
    assert delete_store.status_code == 404
    assert update_room.status_code == 404
    assert delete_room.status_code == 404
    assert Store.objects.filter(pk=other_store.id).exists()
    assert Room.objects.filter(pk=other_room.id, name='Other Room').exists()
    assert test_store.company_id == test_company.id


def test_class_record_update_complete_batch_cross_tenant(
    api_client,
    trainer_user,
    student_user,
    test_company,
    test_store,
):
    record = ClassRecord.objects.create(
        company=test_company,
        student=student_user,
        trainer=trainer_user,
        store=test_store,
        class_date=timezone.localdate(),
        theme='Draft',
        session_number=1,
        pose_sequence={
            'warmup': [],
            'main': [],
            'cooldown': [],
        },
        status='draft',
    )
    other, other_store = _other_company('9105')
    other_trainer = _user('13991050001', UserRole.TRAINER, other, other_store)
    other_student = _user('13991050002', UserRole.STUDENT, other, other_store)
    foreign_record = ClassRecord.objects.create(
        company=other,
        student=other_student,
        trainer=other_trainer,
        store=other_store,
        class_date=timezone.localdate(),
        theme='Foreign',
        session_number=1,
        pose_sequence={'warmup': [], 'main': [], 'cooldown': []},
        status='draft',
    )
    foreign_schedule = _schedule(
        other,
        other_store,
        _room(other_store, 'Batch Room'),
        _template(other, 'Batch Course'),
        other_trainer,
        days=7,
    )

    api_client.force_authenticate(trainer_user)
    patched = api_client.patch(
        f'/api/class-records/{foreign_record.id}/',
        {'theme': 'Hacked'},
        format='json',
    )
    completed = api_client.post(
        f'/api/class-records/{foreign_record.id}/complete/',
        {},
        format='json',
    )
    unlinked = api_client.post(
        f'/api/class-records/{foreign_record.id}/unlink/',
        {},
        format='json',
    )
    batched = api_client.post(
        '/api/training/batch-records/',
        {
            'schedule_id': foreign_schedule.id,
            'common_data': {
                'theme': 'Batch',
                'pose_sequence': {'warmup': [], 'main': [], 'cooldown': []},
            },
            'student_overrides': {},
        },
        format='json',
    )

    assert patched.status_code == 404
    assert completed.status_code == 404
    assert unlinked.status_code == 404
    assert batched.status_code == 400
    foreign_record.refresh_from_db()
    assert foreign_record.theme == 'Foreign'
    assert foreign_record.status == 'draft'
    assert ClassRecord.objects.filter(pk=record.id, status='draft').exists()


def test_training_plan_mutations_cross_tenant(
    api_client,
    trainer_user,
    student_user,
    test_company,
    test_store,
):
    profile = student_user.student_profile
    plan = TrainingPlan.objects.create(
        company=test_company,
        student=profile,
        trainer=trainer_user,
        title='Home Plan',
        start_date=timezone.localdate(),
        end_date=timezone.localdate() + timedelta(days=30),
        target_frequency_per_week=2,
        goal_description='Home',
        focus_tags=[],
        status='active',
    )
    other, other_store = _other_company('9106')
    other_trainer = _user('13991060001', UserRole.TRAINER, other, other_store)
    other_student = _user('13991060002', UserRole.STUDENT, other, other_store)
    other_profile = _profile(other_student, other, other_store, other_trainer)
    foreign_plan = TrainingPlan.objects.create(
        company=other,
        student=other_profile,
        trainer=other_trainer,
        title='Foreign Plan',
        start_date=timezone.localdate(),
        end_date=timezone.localdate() + timedelta(days=30),
        target_frequency_per_week=2,
        goal_description='Foreign',
        focus_tags=[],
        status='active',
    )

    api_client.force_authenticate(trainer_user)
    patched = api_client.patch(
        f'/api/training-plans/{foreign_plan.id}/',
        {'title': 'Hacked'},
        format='json',
    )
    deleted = api_client.delete(f'/api/training-plans/{foreign_plan.id}/')
    completed = api_client.post(
        f'/api/training-plans/{foreign_plan.id}/complete/',
        {},
        format='json',
    )
    paused = api_client.post(
        f'/api/training-plans/{foreign_plan.id}/pause/',
        {},
        format='json',
    )

    assert patched.status_code == 404
    assert deleted.status_code == 404
    assert completed.status_code == 404
    assert paused.status_code == 404
    foreign_plan.refresh_from_db()
    assert foreign_plan.title == 'Foreign Plan'
    assert foreign_plan.status == 'active'
    assert TrainingPlan.objects.filter(pk=plan.id, status='active').exists()
    assert test_store.company_id == test_company.id


def test_update_student_cross_tenant(
    api_client,
    trainer_user,
    student_user,
):
    profile = student_user.student_profile
    other, other_store = _other_company('9107')
    other_trainer = _user('13991070001', UserRole.TRAINER, other, other_store)

    api_client.force_authenticate(other_trainer)
    response = api_client.patch(
        f'/api/students/{profile.id}/',
        {'training_goal': 'Hacked'},
        format='json',
    )

    assert response.status_code == 404
    profile.refresh_from_db()
    assert profile.training_goal != 'Hacked'
    assert trainer_user.role == UserRole.TRAINER


def test_reminder_actions_cross_tenant(
    api_client,
    company_admin_user,
    trainer_user,
    student_user,
    test_company,
    test_store,
):
    ClassRecord.objects.create(
        company=test_company,
        student=student_user,
        trainer=trainer_user,
        store=test_store,
        class_date=timezone.localdate(),
        theme='Reminder Draft',
        session_number=1,
        pose_sequence={'warmup': [], 'main': [], 'cooldown': []},
        status='draft',
    )

    api_client.force_authenticate(company_admin_user)
    listed = api_client.get('/api/reminders/')
    assert listed.status_code == 200
    items = listed.data['data']['items']
    assert items, 'expected at least one reminder for company A'
    reminder_id = items[0]['id']

    other, other_store = _other_company('9108')
    other_admin = _user(
        '13991080001',
        UserRole.COMPANY_ADMIN,
        other,
        other_store,
    )
    api_client.force_authenticate(other_admin)
    read = api_client.post(f'/api/reminders/{reminder_id}/read/', {}, format='json')
    dismiss = api_client.post(
        f'/api/reminders/{reminder_id}/dismiss/',
        {},
        format='json',
    )

    assert read.status_code == 404
    assert dismiss.status_code == 404
    assert not ReminderState.objects.filter(user=other_admin).exists()


def test_body_assessment_update_delete_cross_tenant(
    api_client,
    trainer_user,
    student_user,
    company_admin_user,
):
    from apps.members.models import BodyAssessment

    profile = student_user.student_profile
    api_client.force_authenticate(trainer_user)
    created = api_client.post(
        '/api/body-assessments/',
        {
            'student': profile.id,
            'assess_date': str(timezone.localdate()),
            'height': 170,
        },
        format='json',
    )
    assert created.status_code == 201
    assessment_id = created.data['data']['id']

    other, other_store = _other_company('9109')
    other_trainer = _user('13991090001', UserRole.TRAINER, other, other_store)
    other_admin = _user(
        '13991090002',
        UserRole.COMPANY_ADMIN,
        other,
        other_store,
    )

    api_client.force_authenticate(other_trainer)
    patched = api_client.patch(
        f'/api/body-assessments/{assessment_id}/',
        {'height': 180},
        format='json',
    )
    api_client.force_authenticate(other_admin)
    deleted = api_client.delete(f'/api/body-assessments/{assessment_id}/')

    assert patched.status_code == 404
    assert deleted.status_code == 404
    assert BodyAssessment.objects.filter(pk=assessment_id, height=170).exists()
    assert company_admin_user.company_id == student_user.company_id


def test_upload_class_media_stamps_uploader_company_only(
    api_client,
    trainer_user,
    test_company,
    tmp_path,
):
    """uploadClassMediaFile always stamps the uploader tenant, never another."""
    import base64
    import shutil
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.test import override_settings

    png = base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYPgPAAEDAQAI'
        'icLsAAAAAElFTkSuQmCC'
    )
    media_root = tmp_path / 'authz-upload-media'
    media_root.mkdir()

    other, other_store = _other_company('9110')
    other_trainer = _user('13991100001', UserRole.TRAINER, other, other_store)

    with override_settings(MEDIA_ROOT=media_root):
        api_client.force_authenticate(trainer_user)
        home = api_client.post(
            '/api/upload/',
            {
                'file': SimpleUploadedFile(
                    'home.png', png, content_type='image/png'
                ),
                'media_type': 'image',
            },
            format='multipart',
        )
        assert home.status_code == 201
        home_asset = UploadedMediaAsset.objects.get(
            file_url=home.data['data']['file_url']
        )
        assert home_asset.company_id == test_company.id
        assert home_asset.uploader_id == trainer_user.id

        api_client.force_authenticate(other_trainer)
        foreign = api_client.post(
            '/api/upload/',
            {
                'file': SimpleUploadedFile(
                    'foreign.png', png, content_type='image/png'
                ),
                'media_type': 'image',
            },
            format='multipart',
        )
        assert foreign.status_code == 201
        foreign_asset = UploadedMediaAsset.objects.get(
            file_url=foreign.data['data']['file_url']
        )
        assert foreign_asset.company_id == other.id
        assert foreign_asset.uploader_id == other_trainer.id
        assert home_asset.company_id != foreign_asset.company_id

    shutil.rmtree(media_root, ignore_errors=True)


def test_class_media_update_delete_cross_tenant(
    api_client,
    trainer_user,
    student_user,
    test_company,
    test_store,
):
    record = ClassRecord.objects.create(
        company=test_company,
        store=test_store,
        student=student_user,
        trainer=trainer_user,
        class_date=timezone.localdate(),
        theme='Media Owner',
        session_number=1,
        pose_sequence={'warmup': [], 'main': [], 'cooldown': []},
        status='draft',
    )
    media = ClassMedia.objects.create(
        class_record=record,
        media_type='image',
        file_url='https://example.test/media/home.png',
        thumbnail_url='',
        caption='keep',
        sort_order=0,
    )
    other, other_store = _other_company('9111')
    other_trainer = _user('13991110001', UserRole.TRAINER, other, other_store)

    api_client.force_authenticate(other_trainer)
    patched = api_client.patch(
        f'/api/class-records/{record.id}/media/{media.id}/',
        {'caption': 'hijacked'},
        format='json',
    )
    deleted = api_client.delete(
        f'/api/class-records/{record.id}/media/{media.id}/'
    )

    assert patched.status_code == 404
    assert deleted.status_code == 404
    media.refresh_from_db()
    assert media.caption == 'keep'
    assert ClassMedia.objects.filter(pk=media.id).exists()


def test_class_template_write_cross_tenant(
    api_client,
    company_admin_user,
    trainer_user,
    test_company,
):
    poses = {'warmup': [], 'main': [], 'cooldown': []}
    other, other_store = _other_company('9112')
    other_trainer = _user('13991120001', UserRole.TRAINER, other, other_store)
    other_course = _template(other, 'Foreign Class Course')
    foreign_template = ClassTemplate.objects.create(
        company=other,
        trainer=other_trainer,
        name='Foreign Shared',
        scope='company_shared',
        course_template=other_course,
        pose_sequence=poses,
        notes_template='',
        is_active=True,
    )

    api_client.force_authenticate(company_admin_user)
    created = api_client.post(
        '/api/class-templates/',
        {
            'trainer': other_trainer.id,
            'name': 'Injected',
            'scope': 'company_shared',
            'course_template': other_course.id,
            'pose_sequence': poses,
        },
        format='json',
    )
    patched = api_client.patch(
        f'/api/class-templates/{foreign_template.id}/',
        {'name': 'Hacked'},
        format='json',
    )
    deleted = api_client.delete(f'/api/class-templates/{foreign_template.id}/')

    assert created.status_code == 400
    assert patched.status_code == 404
    assert deleted.status_code == 404
    foreign_template.refresh_from_db()
    assert foreign_template.name == 'Foreign Shared'
    assert ClassTemplate.objects.filter(
        company=test_company,
        trainer=trainer_user,
        name='Injected',
    ).count() == 0


def test_company_write_authz_cross_tenant(
    api_client,
    company_admin_user,
    test_company,
):
    other, _ = _other_company('9113')
    today = timezone.localdate()

    api_client.force_authenticate(company_admin_user)
    created = api_client.post(
        '/api/companies/',
        {
            'name': 'Should Fail Co',
            'contact_person': 'X',
            'contact_phone': '13991130000',
            'contract_start': str(today),
            'contract_end': str(today + timedelta(days=30)),
        },
        format='json',
    )
    patched = api_client.patch(
        f'/api/companies/{other.id}/',
        {'name': 'Hacked Co'},
        format='json',
    )
    deleted_foreign = api_client.delete(f'/api/companies/{other.id}/')
    deleted_own = api_client.delete(f'/api/companies/{test_company.id}/')

    assert created.status_code == 403
    assert patched.status_code == 404
    assert deleted_foreign.status_code == 403
    assert deleted_own.status_code == 403
    other.refresh_from_db()
    assert other.name.startswith('Authz Tenant')
    assert Company.objects.filter(pk=test_company.id).exists()
    assert not Company.objects.filter(name='Should Fail Co').exists()
