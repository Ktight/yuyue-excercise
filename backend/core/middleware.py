"""Project middleware components."""

import logging
import time
import uuid

from django.utils.deprecation import MiddlewareMixin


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
            logger.exception(
                'request_failed',
                extra={
                    'request_id': request.request_id,
                    'http_method': request.method,
                    'http_path': request.path,
                    'duration_ms': round(
                        (time.perf_counter() - started_at) * 1000,
                        2,
                    ),
                },
            )
            raise
        response['X-Request-ID'] = request.request_id
        logger.info(
            'request_completed',
            extra={
                'request_id': request.request_id,
                'http_method': request.method,
                'http_path': request.path,
                'status_code': response.status_code,
                'duration_ms': round(
                    (time.perf_counter() - started_at) * 1000,
                    2,
                ),
            },
        )
        return response
