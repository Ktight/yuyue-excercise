"""Project middleware components."""

import logging
import time
import uuid

from django.utils.deprecation import MiddlewareMixin

from core.metrics import observe_request


logger = logging.getLogger('yuyuelian.http')


class TenantMiddleware(MiddlewareMixin):
    """Expose the authenticated user's tenant on API requests."""

    def process_request(self, request):
        if not request.path.startswith('/api/'):
            return None

        request.company_id = None
        user = getattr(request, 'user', None)
        if user is not None and user.is_authenticated:
            request.company_id = getattr(user, 'company_id', None)

        return None


class RequestIDMiddleware:
    """Attach a stable request identifier to requests and responses."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = f'req_{uuid.uuid4().hex}'
        started_at = time.perf_counter()
        try:
            response = self.get_response(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
            observe_request(
                method=request.method,
                path=request.path,
                status_code=500,
                duration_ms=duration_ms,
            )
            logger.exception(
                'request_failed',
                extra={
                    'request_id': request.request_id,
                    'http_method': request.method,
                    'http_path': request.path,
                    'duration_ms': duration_ms,
                },
            )
            raise
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        response['X-Request-ID'] = request.request_id
        if request.path.startswith('/api/'):
            observe_request(
                method=request.method,
                path=request.path,
                status_code=response.status_code,
                duration_ms=duration_ms,
            )
        logger.info(
            'request_completed',
            extra={
                'request_id': request.request_id,
                'http_method': request.method,
                'http_path': request.path,
                'status_code': response.status_code,
                'duration_ms': duration_ms,
            },
        )
        return response
