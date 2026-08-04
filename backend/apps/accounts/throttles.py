"""Rate limits for credential-based authentication endpoints."""

from hashlib import sha256
from hmac import new as hmac_new

from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle


class LoginIPRateThrottle(SimpleRateThrottle):
    scope = 'login_ip'

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }


class LoginPhoneRateThrottle(SimpleRateThrottle):
    scope = 'login_phone'

    def get_cache_key(self, request, view):
        phone = str(request.data.get('phone', '')).strip()
        if not phone:
            return None
        phone_digest = hmac_new(
            settings.SECRET_KEY.encode('utf-8'),
            phone.encode('utf-8'),
            sha256,
        ).hexdigest()
        return self.cache_format % {
            'scope': self.scope,
            'ident': phone_digest,
        }


class TokenRefreshIPRateThrottle(SimpleRateThrottle):
    """Limit anonymous refresh attempts by the originating client IP."""

    scope = 'token_refresh_ip'

    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }


class AuthenticatedUserRateThrottle(SimpleRateThrottle):
    """Base throttle for security-sensitive authenticated mutations."""

    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = str(request.user.pk)
        else:
            ident = self.get_ident(request)
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident,
        }


class CredentialActionRateThrottle(AuthenticatedUserRateThrottle):
    scope = 'credential_action_user'


class BookingActionRateThrottle(AuthenticatedUserRateThrottle):
    scope = 'booking_action_user'


class _AnonymousIPThrottle(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }


class VerificationIPRateThrottle(_AnonymousIPThrottle):
    scope = 'verification_ip'


class VerificationIPDailyRateThrottle(_AnonymousIPThrottle):
    scope = 'verification_ip_daily'


class RegistrationIPRateThrottle(_AnonymousIPThrottle):
    scope = 'registration_ip'


class VerificationPhoneRateThrottle(SimpleRateThrottle):
    scope = 'verification_phone'

    def get_cache_key(self, request, view):
        phone = str(request.data.get('phone', '')).strip()
        if not phone:
            return None
        digest = hmac_new(
            settings.SECRET_KEY.encode('utf-8'),
            phone.encode('utf-8'),
            sha256,
        ).hexdigest()
        return self.cache_format % {'scope': self.scope, 'ident': digest}


class VerificationPhoneDailyRateThrottle(VerificationPhoneRateThrottle):
    scope = 'verification_phone_daily'


class VerificationDeviceRateThrottle(SimpleRateThrottle):
    scope = 'verification_device'

    def get_cache_key(self, request, view):
        device_id = str(request.data.get('device_id', '')).strip()
        if not device_id:
            return None
        digest = hmac_new(
            settings.SECRET_KEY.encode('utf-8'),
            device_id.encode('utf-8'),
            sha256,
        ).hexdigest()
        return self.cache_format % {'scope': self.scope, 'ident': digest}
