from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import SecurityAuditEvent, User, VerificationChallenge
from apps.members.models import StudentProfile
from core.constants import ProfileClaimStatus, UserRole


pytestmark = pytest.mark.django_db


class CapturingSMSBackend:
    code = None

    def send_verification_code(self, *, phone, code, purpose, expires_in):
        self.code = code


def verified_token(api_client, phone):
    backend = CapturingSMSBackend()
    with patch(
        'apps.accounts.registration.import_string',
        return_value=lambda: backend,
    ):
        sent = api_client.post(
            '/api/auth/verification-codes/',
            {
                'phone': phone,
                'purpose': 'student_registration',
                'device_id': f'device-{phone}',
            },
            format='json',
        )
    assert sent.status_code == 202
    verified = api_client.post(
        '/api/auth/verification-codes/verify/',
        {
            'phone': phone,
            'purpose': 'student_registration',
            'code': backend.code,
        },
        format='json',
    )
    assert verified.status_code == 200
    return verified.data['data']['verification_token']


def registration_payload(token, **overrides):
    payload = {
        'verification_token': token,
        'password': 'RegistrationPass123!',
        'display_name': '新学员',
        'consent_version': '2026-08',
    }
    payload.update(overrides)
    return payload


def test_minimal_registration_creates_login_ready_student(api_client):
    cache.clear()
    phone = '13860000001'
    token = verified_token(api_client, phone)

    response = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token),
        format='json',
    )

    assert response.status_code == 201
    data = response.data['data']
    assert data['account_status'] == 'active'
    assert data['user'] == {
        'id': data['user']['id'],
        'phone': phone,
        'name': '新学员',
        'role': UserRole.STUDENT,
    }
    assert data['access_token'] and data['refresh_token']
    assert 'store_membership_status' not in data
    assert 'trainer_assignment_status' not in data
    assert 'next_action' not in data

    user = User.objects.get(phone=phone)
    profile = StudentProfile.objects.get(user=user)
    assert user.company_id is None and user.store_id is None
    assert profile.company_id is None and profile.home_store_id is None
    assert profile.claim_status == ProfileClaimStatus.CLAIMED
    assert SecurityAuditEvent.objects.filter(
        event_type='student_registration',
        target_id=str(profile.id),
        outcome='success',
    ).exists()

    login = api_client.post(
        '/api/auth/login/',
        {'phone': phone, 'password': 'RegistrationPass123!'},
        format='json',
    )
    assert login.status_code == 200
    cache.clear()


def test_registration_rejects_fields_from_removed_complex_flow(api_client):
    token = verified_token(api_client, '13860000002')

    response = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token, invitation_code='removed-field'),
        format='json',
    )

    assert response.status_code == 400
    assert 'invitation_code' in str(response.data['errors'])
    assert not User.objects.filter(phone='13860000002').exists()


def test_legacy_prebuilt_profile_is_not_claimed(api_client, test_company, test_store):
    phone = '13860000003'
    profile = StudentProfile.objects.create(
        user=None,
        phone_normalized=phone,
        display_name='历史预建档案',
        claim_status=ProfileClaimStatus.UNCLAIMED,
        company=test_company,
        home_store=test_store,
    )
    token = verified_token(api_client, phone)

    response = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token),
        format='json',
    )

    assert response.status_code == 409
    assert response.data['code'] == 'REGISTRATION_LEGACY_PROFILE_CONFLICT'
    profile.refresh_from_db()
    assert profile.user_id is None
    assert profile.claim_status == ProfileClaimStatus.UNCLAIMED
    assert not User.objects.filter(phone=phone).exists()


def test_admin_student_creation_requires_password(
    api_client,
    company_admin_user,
    test_store,
):
    api_client.force_authenticate(company_admin_user)
    today = timezone.localdate()
    response = api_client.post(
        '/api/students/',
        {
            'user': {'name': '后台创建学员', 'phone': '13860000004'},
            'home_store': test_store.id,
            'gender': 'female',
            'emergency_contact': '',
            'member_card_type': 'count',
            'member_card_start': str(today),
            'member_card_expire': str(today + timedelta(days=30)),
            'health_notes': '',
            'injury_history': '',
            'contraindications': '',
            'training_goal': '',
            'preferred_style': '',
        },
        format='json',
    )
    assert response.status_code == 400
    assert 'password' in str(response.data['errors']['user'])
    assert not StudentProfile.objects.filter(
        phone_normalized='13860000004'
    ).exists()


def test_verification_token_is_single_use(api_client):
    cache.clear()
    phone = '13860000005'
    token = verified_token(api_client, phone)
    first = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token),
        format='json',
    )
    replay = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token),
        format='json',
    )
    assert first.status_code == 201
    assert replay.status_code == 400
    assert replay.data['code'] == 'AUTH_VERIFICATION_INVALID'
    assert User.objects.filter(phone=phone).count() == 1
    cache.clear()


def test_wrong_and_expired_verification_codes_have_stable_errors(api_client):
    cache.clear()
    backend = CapturingSMSBackend()
    phone = '13860000006'
    with patch(
        'apps.accounts.registration.import_string',
        return_value=lambda: backend,
    ):
        sent = api_client.post(
            '/api/auth/verification-codes/',
            {'phone': phone, 'purpose': 'student_registration'},
            format='json',
        )
    assert sent.status_code == 202
    wrong_code = '000000' if backend.code != '000000' else '000001'
    wrong = api_client.post(
        '/api/auth/verification-codes/verify/',
        {'phone': phone, 'purpose': 'student_registration', 'code': wrong_code},
        format='json',
    )
    assert wrong.status_code == 400
    assert wrong.data['code'] == 'AUTH_VERIFICATION_INVALID'

    VerificationChallenge.objects.filter(phone=phone).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    expired = api_client.post(
        '/api/auth/verification-codes/verify/',
        {'phone': phone, 'purpose': 'student_registration', 'code': backend.code},
        format='json',
    )
    assert expired.status_code == 400
    assert expired.data['code'] == 'AUTH_VERIFICATION_EXPIRED'
    cache.clear()


def test_verification_send_has_stable_phone_rate_limit(api_client):
    cache.clear()
    backend = CapturingSMSBackend()
    payload = {
        'phone': '13860000007',
        'purpose': 'student_registration',
        'device_id': 'rate-limit-device',
    }
    with patch(
        'apps.accounts.registration.import_string',
        return_value=lambda: backend,
    ):
        responses = [
            api_client.post('/api/auth/verification-codes/', payload, format='json')
            for _ in range(6)
        ]
    assert [response.status_code for response in responses[:5]] == [202] * 5
    assert responses[5].status_code == 429
    assert responses[5].data['code'] == 'AUTH_VERIFICATION_RATE_LIMITED'
    assert int(responses[5]['Retry-After']) > 0
    cache.clear()


def test_verified_existing_phone_cannot_create_duplicate(api_client, student_user):
    cache.clear()
    token = verified_token(api_client, student_user.phone)
    response = api_client.post(
        '/api/auth/student-registration/',
        registration_payload(token),
        format='json',
    )
    assert response.status_code == 409
    assert response.data['code'] == 'AUTH_PHONE_ALREADY_REGISTERED'
    assert User.objects.filter(phone=student_user.phone).count() == 1
    cache.clear()
