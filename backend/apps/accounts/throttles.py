"""Rate limits for credential-based authentication endpoints."""

from hashlib import sha256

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
        phone_digest = sha256(phone.encode('utf-8')).hexdigest()
        return self.cache_format % {
            'scope': self.scope,
            'ident': phone_digest,
        }
