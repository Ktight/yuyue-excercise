import pytest
from django.utils import timezone

from apps.members.models import StudentProfile


pytestmark = pytest.mark.django_db


def test_student_filters_reject_invalid_and_excessive_values(
    api_client,
    trainer_user,
):
    api_client.force_authenticate(trainer_user)

    invalid_store = api_client.get('/api/students/?store_id=invalid')
    excessive_days = api_client.get('/api/students/?expiring_days=999999999')

    assert invalid_store.status_code == 400
    assert excessive_days.status_code == 400


def test_student_create_rejects_unknown_contract_fields(
    api_client,
    trainer_user,
):
    api_client.force_authenticate(trainer_user)

    response = api_client.post(
        '/api/students/',
        {'unexpected_privileged_field': True},
        format='json',
    )

    assert response.status_code == 400
    assert 'non_field_errors' in response.data['errors']


def test_body_assessment_trend_rejects_invalid_dates(
    api_client,
    trainer_user,
    student_user,
):
    api_client.force_authenticate(trainer_user)
    profile_id = student_user.student_profile.id

    response = api_client.get(
        f'/api/students/{profile_id}/body-assessment-trend/'
        '?date_from=2026-02-01&date_to=2026-01-01'
    )

    assert response.status_code == 400
    assert 'date_to' in response.data['errors']


def test_superadmin_student_create_derives_company_from_home_store(
    api_client,
    superadmin_user,
    test_company,
    test_store,
    trainer_user,
):
    today = timezone.localdate()
    api_client.force_authenticate(superadmin_user)

    response = api_client.post(
        '/api/students/',
        {
            'user': {
                'name': 'Superadmin Student',
                'phone': '13970000000',
                'password': 'TestPass123!',
            },
            'home_store': test_store.id,
            'primary_trainer': trainer_user.id,
            'gender': 'female',
            'emergency_contact': '13970000001',
            'member_card_type': 'count',
            'member_card_start': str(today),
            'member_card_expire': str(today.replace(year=today.year + 1)),
            'member_card_balance': 5,
            'health_notes': '无',
            'injury_history': '无',
            'contraindications': '无',
            'training_goal': 'Secure onboarding',
            'preferred_style': 'Private',
        },
        format='json',
    )

    assert response.status_code == 201, response.data
    profile = StudentProfile.objects.get(user__phone='13970000000')
    assert profile.company_id == test_company.id
