"""Transactional services for minimal, login-ready student registration."""

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.module_loading import import_string

from apps.members.models import StudentProfile
from core.constants import (
    AccountStatus,
    ProfileClaimStatus,
    UserRole,
)
from core.exceptions import ContractAPIException

from .models import (
    SecurityAuditEvent,
    User,
    VerificationChallenge,
)
from .serializers import token_lifetime_payload
from .services import issue_refresh_token


logger = logging.getLogger(__name__)


class RegistrationError(ContractAPIException):
    def __init__(self, *, code, message, status_code=400, errors=None):
        self.error_code = code
        self.status_code = status_code
        super().__init__(message=message, errors=errors)


def normalize_phone(value):
    return str(value).strip()


def _digest(value, context):
    return hmac.new(
        settings.SECRET_KEY.encode('utf-8'),
        f'{context}:{value}'.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()


def _audit(event_type, *, request=None, actor=None, company=None, target=None,
           outcome='success', metadata=None):
    SecurityAuditEvent.objects.create(
        event_type=event_type,
        actor=actor,
        company=company,
        target_type=target.__class__.__name__ if target else '',
        target_id=str(target.pk) if target else '',
        outcome=outcome,
        request_id=getattr(request, 'request_id', '') if request else '',
        metadata=metadata or {},
    )


def issue_verification_code(*, phone, purpose, request=None):
    phone = normalize_phone(phone)
    code = f'{secrets.randbelow(1_000_000):06d}'
    now = timezone.now()
    ttl = int(getattr(settings, 'REGISTRATION_CODE_TTL_SECONDS', 300))
    backend_path = getattr(
        settings,
        'SMS_BACKEND',
        'apps.accounts.sms_backends.DisabledSMSBackend',
    )
    challenge = None
    try:
        backend = import_string(backend_path)()
        resolve = getattr(backend, 'resolve_outbound_code', None)
        if callable(resolve):
            code = resolve(phone=phone, generated_code=code)
        challenge = VerificationChallenge.objects.create(
            phone=phone,
            purpose=purpose,
            code_digest=_digest(code, f'code:{phone}:{purpose}'),
            expires_at=now + timedelta(seconds=ttl),
        )
        backend.send_verification_code(
            phone=phone,
            code=code,
            purpose=purpose,
            expires_in=ttl,
        )
    except Exception as exc:
        if challenge is not None:
            challenge.delete()
        logger.warning(
            'Verification delivery failed',
            extra={
                'request_id': getattr(request, 'request_id', '') if request else '',
                'purpose': purpose,
            },
        )
        if isinstance(exc, ImproperlyConfigured):
            logger.info('SMS backend is not configured')
        raise RegistrationError(
            code='AUTH_VERIFICATION_DELIVERY_UNAVAILABLE',
            message='验证码服务暂时不可用',
            status_code=503,
        ) from None
    _audit(
        'verification_code_issued',
        request=request,
        outcome='accepted',
        metadata={'purpose': purpose},
    )
    return {'accepted': True, 'retry_after': 60, 'expires_in': ttl}


@transaction.atomic
def verify_code(*, phone, purpose, code, request=None):
    now = timezone.now()
    challenge = (
        VerificationChallenge.objects.select_for_update()
        .filter(
            phone=normalize_phone(phone),
            purpose=purpose,
            consumed_at__isnull=True,
        )
        .order_by('-created_at')
        .first()
    )
    if challenge is None or challenge.expires_at <= now:
        raise RegistrationError(
            code='AUTH_VERIFICATION_EXPIRED',
            message='验证码已过期，请重新获取',
        )
    max_attempts = int(getattr(settings, 'REGISTRATION_CODE_MAX_ATTEMPTS', 5))
    if challenge.attempts >= max_attempts:
        raise RegistrationError(
            code='AUTH_VERIFICATION_INVALID',
            message='验证码无效',
        )
    challenge.attempts += 1
    expected = _digest(str(code), f'code:{challenge.phone}:{purpose}')
    if not hmac.compare_digest(challenge.code_digest, expected):
        challenge.save(update_fields=['attempts'])
        raise RegistrationError(
            code='AUTH_VERIFICATION_INVALID',
            message='验证码无效',
        )
    raw_token = secrets.token_urlsafe(32)
    token_ttl = int(getattr(settings, 'REGISTRATION_TOKEN_TTL_SECONDS', 600))
    challenge.verified_at = now
    challenge.token_digest = _digest(raw_token, 'verification-token')
    challenge.token_expires_at = now + timedelta(seconds=token_ttl)
    challenge.save(
        update_fields=[
            'attempts', 'verified_at', 'token_digest', 'token_expires_at'
        ]
    )
    _audit(
        'verification_code_verified',
        request=request,
        outcome='success',
        metadata={'purpose': purpose},
    )
    return {'verification_token': raw_token, 'expires_in': token_ttl}


def _lock_verification_token(raw_token):
    digest = _digest(raw_token, 'verification-token')
    now = timezone.now()
    challenge = (
        VerificationChallenge.objects.select_for_update()
        .filter(
            token_digest=digest,
            verified_at__isnull=False,
            consumed_at__isnull=True,
            token_expires_at__gt=now,
        )
        .first()
    )
    if challenge is None:
        raise RegistrationError(
            code='AUTH_VERIFICATION_INVALID',
            message='验证凭证无效、已过期或已使用',
        )
    return challenge


def register_student(*, verification_token, password, display_name,
                     consent_version, request=None):
    """Create one login-ready student account using the minimal public flow."""
    try:
        return _register_student_atomic(
            verification_token=verification_token,
            password=password,
            display_name=display_name,
            consent_version=consent_version,
            request=request,
        )
    except RegistrationError as exc:
        _audit(
            'student_registration',
            request=request,
            outcome='conflict' if exc.status_code == 409 else 'denied',
            metadata={'error_code': exc.error_code},
        )
        raise


@transaction.atomic
def _register_student_atomic(*, verification_token, password, display_name,
                             consent_version, request=None):
    challenge = _lock_verification_token(verification_token)
    phone = challenge.phone
    if User.objects.select_for_update().filter(phone=phone).exists():
        raise RegistrationError(
            code='AUTH_PHONE_ALREADY_REGISTERED',
            message='该手机号已有关联账号，请登录或找回密码',
            status_code=409,
        )

    if StudentProfile.objects.select_for_update().filter(
        phone_normalized=phone,
        user__isnull=True,
    ).exists():
        raise RegistrationError(
            code='REGISTRATION_LEGACY_PROFILE_CONFLICT',
            message='该手机号存在历史档案，请联系管理员完成数据清理后重试',
            status_code=409,
        )

    now = timezone.now()
    try:
        user = User.objects.create_user(
            phone=phone,
            password=password,
            name=display_name,
            role=UserRole.STUDENT,
            company=None,
            store=None,
            account_status=AccountStatus.ACTIVE,
            is_active=True,
            consent_version=consent_version,
            consented_at=now,
        )
    except IntegrityError:
        raise RegistrationError(
            code='AUTH_PHONE_ALREADY_REGISTERED',
            message='该手机号已有关联账号，请登录或找回密码',
            status_code=409,
        ) from None

    profile = StudentProfile.objects.create(
        user=user,
        phone_normalized=phone,
        display_name=display_name,
        claim_status=ProfileClaimStatus.CLAIMED,
        company=None,
        home_store=None,
    )

    challenge.consumed_at = now
    challenge.save(update_fields=['consumed_at'])
    _audit(
        'student_registration',
        request=request,
        actor=user,
        target=profile,
        outcome='success',
        metadata={'registration_flow': 'minimal'},
    )
    refresh = issue_refresh_token(user)
    return {
        'registration_id': f'reg_{profile.pk}',
        'account_status': user.account_status,
        'user': {
            'id': user.pk,
            'phone': user.phone,
            'name': user.name,
            'role': user.role,
        },
        'access_token': str(refresh.access_token),
        'refresh_token': str(refresh),
        'token_type': 'Bearer',
        **token_lifetime_payload(),
    }
