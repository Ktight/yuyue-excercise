from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from core.constants import AccountStatus
from apps.accounts.models import SecurityAuditEvent


pytestmark = pytest.mark.django_db


def test_login_success_returns_tokens_and_user(api_client, company_admin_user):
    response = api_client.post(
        '/api/auth/login/',
        {
            'phone': company_admin_user.phone,
            'password': 'TestPass123!',
        },
        format='json',
    )

    assert response.status_code == 200
    assert response.data['code'] == 'OK'
    assert response.data['data']['access_token']
    assert response.data['data']['refresh_token']
    assert response.data['data']['user']['id'] == company_admin_user.id


def test_login_failure_rejects_invalid_password(api_client, company_admin_user):
    response = api_client.post(
        '/api/auth/login/',
        {
            'phone': company_admin_user.phone,
            'password': 'incorrect-password',
        },
        format='json',
    )

    assert response.status_code == 401
    assert response.data['code'] == 'INVALID_CREDENTIALS'


def test_login_missing_account_performs_dummy_password_hash(api_client):
    with patch('apps.accounts.serializers.User.set_password') as set_password:
        response = api_client.post(
            '/api/auth/login/',
            {
                'phone': '13928888888',
                'password': 'incorrect-password',
            },
            format='json',
        )

    assert response.status_code == 401
    assert response.data['code'] == 'INVALID_CREDENTIALS'
    set_password.assert_called_once_with('incorrect-password')


def test_login_is_rate_limited_by_phone(api_client):
    cache.clear()
    payload = {
        'phone': '13919999999',
        'password': 'incorrect-password',
    }

    responses = [
        api_client.post('/api/auth/login/', payload, format='json')
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
    cache.clear()


def test_refresh_is_rate_limited_by_ip(api_client):
    cache.clear()
    responses = [
        api_client.post(
            '/api/auth/refresh/',
            {'refresh_token': 'invalid-token'},
            format='json',
        )
        for _ in range(31)
    ]

    assert [response.status_code for response in responses[:30]] == [401] * 30
    assert responses[30].status_code == 429
    assert responses[30].data['code'] == 'RATE_LIMITED'
    cache.clear()


def test_password_change_is_rate_limited_by_user(
    api_client,
    company_admin_user,
):
    cache.clear()
    api_client.force_authenticate(company_admin_user)
    responses = [
        api_client.post(
            '/api/auth/change-password/',
            {
                'old_password': 'wrong-password',
                'new_password': 'ReplacementPass123!',
            },
            format='json',
        )
        for _ in range(11)
    ]

    assert [response.status_code for response in responses[:10]] == [400] * 10
    assert responses[10].status_code == 429
    assert responses[10].data['code'] == 'RATE_LIMITED'
    cache.clear()


def test_expired_access_token_is_rejected(api_client, company_admin_user):
    token = AccessToken.for_user(company_admin_user)
    token.set_exp(
        from_time=timezone.now(),
        lifetime=timedelta(seconds=-1),
    )
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    response = api_client.get('/api/auth/me/')

    assert response.status_code == 401
    assert response.data['code'] == 'UNAUTHORIZED'


def test_disabled_account_cannot_refresh_tokens(api_client, company_admin_user):
    refresh = RefreshToken.for_user(company_admin_user)
    company_admin_user.account_status = AccountStatus.DISABLED
    company_admin_user.save(update_fields=['account_status'])

    response = api_client.post(
        '/api/auth/refresh/',
        {'refresh_token': str(refresh)},
        format='json',
    )

    assert response.status_code == 401
    assert response.data['code'] == 'REFRESH_TOKEN_INVALID'


def test_password_change_immediately_invalidates_existing_access_and_refresh(
    api_client,
    company_admin_user,
):
    login = api_client.post(
        '/api/auth/login/',
        {'phone': company_admin_user.phone, 'password': 'TestPass123!'},
        format='json',
    )
    access_token = login.data['data']['access_token']
    refresh_token = login.data['data']['refresh_token']
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')

    changed = api_client.post(
        '/api/auth/change-password/',
        {
            'old_password': 'TestPass123!',
            'new_password': 'ChangedPass456!',
        },
        format='json',
    )
    assert changed.status_code == 200

    stale_access = api_client.get('/api/auth/me/')
    assert stale_access.status_code == 401
    assert stale_access.data['code'] == 'UNAUTHORIZED'

    api_client.credentials()
    stale_refresh = api_client.post(
        '/api/auth/refresh/',
        {'refresh_token': refresh_token},
        format='json',
    )
    assert stale_refresh.status_code == 401
    assert stale_refresh.data['code'] == 'REFRESH_TOKEN_INVALID'
    assert SecurityAuditEvent.objects.filter(
        event_type='password_changed',
        actor=company_admin_user,
        target_id=str(company_admin_user.id),
    ).exists()


def test_role_permissions_protect_management_apis(
    api_client,
    company_admin_user,
    trainer_user,
    student_user,
):
    api_client.force_authenticate(company_admin_user)
    admin_response = api_client.get('/api/users/')
    assert admin_response.status_code == 200

    api_client.force_authenticate(trainer_user)
    trainer_admin_response = api_client.get('/api/users/')
    trainer_student_response = api_client.get('/api/students/')
    assert trainer_admin_response.status_code == 403
    assert trainer_student_response.status_code == 200

    api_client.force_authenticate(student_user)
    student_response = api_client.get('/api/students/')
    assert student_response.status_code == 403
