"""SMS sandbox backend coverage without external provider credentials."""

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

from apps.accounts.sms_backends import SandboxSMSBackend


@override_settings(
    SMS_SANDBOX_PHONES='13860000001,13860000002',
    SMS_SANDBOX_FIXED_CODE='654321',
)
def test_sandbox_backend_accepts_allowlisted_phone():
    backend = SandboxSMSBackend()
    assert backend.resolve_outbound_code(
        phone='13860000001',
        generated_code='111111',
    ) == '654321'
    result = backend.send_verification_code(
        phone='13860000001',
        code='654321',
        purpose='student_registration',
        expires_in=300,
    )
    assert result['sandbox'] is True


@override_settings(
    SMS_SANDBOX_PHONES='13860000001',
    SMS_SANDBOX_FIXED_CODE='000000',
)
def test_sandbox_backend_rejects_unknown_phone():
    backend = SandboxSMSBackend()
    with pytest.raises(RuntimeError, match='allowlist'):
        backend.resolve_outbound_code(phone='13999999999', generated_code='1')
    with pytest.raises(RuntimeError, match='allowlist'):
        backend.send_verification_code(
            phone='13999999999',
            code='000000',
            purpose='student_registration',
            expires_in=300,
        )


@override_settings(SMS_SANDBOX_PHONES='', SMS_SANDBOX_FIXED_CODE='000000')
def test_sandbox_backend_requires_allowlist():
    with pytest.raises(ImproperlyConfigured, match='SMS_SANDBOX_PHONES'):
        SandboxSMSBackend()


@override_settings(
    SMS_BACKEND='apps.accounts.sms_backends.SandboxSMSBackend',
    SMS_SANDBOX_PHONES='13861112222',
    SMS_SANDBOX_FIXED_CODE='424242',
)
@pytest.mark.django_db
def test_sandbox_registration_e2e_and_non_allowlisted_503(api_client):
    allowlisted = api_client.post(
        '/api/auth/verification-codes/',
        {'phone': '13861112222', 'purpose': 'student_registration'},
        format='json',
    )
    assert allowlisted.status_code in {200, 202}

    verified = api_client.post(
        '/api/auth/verification-codes/verify/',
        {
            'phone': '13861112222',
            'purpose': 'student_registration',
            'code': '424242',
        },
        format='json',
    )
    assert verified.status_code == 200
    assert verified.data['data']['verification_token']

    denied = api_client.post(
        '/api/auth/verification-codes/',
        {'phone': '13900001111', 'purpose': 'student_registration'},
        format='json',
    )
    assert denied.status_code == 503
    assert denied.data['code'] == 'AUTH_VERIFICATION_DELIVERY_UNAVAILABLE'
