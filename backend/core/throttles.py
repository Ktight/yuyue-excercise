"""Rate limits shared by authenticated business mutation endpoints."""

from rest_framework.permissions import SAFE_METHODS
from rest_framework.throttling import SimpleRateThrottle


class BusinessMutationRateThrottle(SimpleRateThrottle):
    """Limit writes while leaving reads and pagination unaffected."""

    scope = 'business_mutation_user'

    def get_cache_key(self, request, view):
        if request.method in SAFE_METHODS:
            return None
        if request.user and request.user.is_authenticated:
            ident = str(request.user.pk)
        else:
            ident = self.get_ident(request)
        return self.cache_format % {
            'scope': self.scope,
            'ident': ident,
        }
