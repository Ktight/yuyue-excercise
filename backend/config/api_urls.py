"""URLs exposed by the API."""

from django.http import HttpResponse
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.decorators import permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.metrics import render_prometheus_text, snapshot
from core.probes import collect_dependency_checks, dependencies_are_ready
from core.responses import success_response


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    """Return a browsable API landing page."""
    return Response({'message': 'API is running'})


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return success_response(data={'status': 'healthy'})


def _dependency_probe_response(request):
    checks = collect_dependency_checks()
    if dependencies_are_ready(checks):
        return success_response(data={'status': 'ready', 'checks': checks})

    failed = [name for name, state in checks.items() if state != 'ready']
    return Response(
        {
            'code': 'SERVICE_NOT_READY',
            'message': 'Service dependencies are not ready.',
            'errors': {'dependencies': failed},
            'request_id': getattr(request, 'request_id', '') or 'req_unknown',
        },
        status=503,
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def readiness_check(request):
    return _dependency_probe_response(request)


@api_view(['GET'])
@permission_classes([AllowAny])
def startup_check(request):
    return _dependency_probe_response(request)


@api_view(['GET'])
@permission_classes([AllowAny])
def metrics_endpoint(request):
    """Expose RED metrics for scrape/debug.

    Default content type is Prometheus text. Pass ``?format=json`` for a
    compact operator snapshot. This endpoint is intentionally not part of the
    frozen public OpenAPI surface.
    """
    if request.query_params.get('format') == 'json':
        return success_response(data=snapshot())
    return HttpResponse(
        render_prometheus_text(),
        content_type='text/plain; version=0.0.4; charset=utf-8',
    )


urlpatterns = [
    path('', api_root, name='api-root'),
    path('health/', health_check, name='health-check'),
    path('readiness/', readiness_check, name='readiness-check'),
    path('startup/', startup_check, name='startup-check'),
    path('metrics/', metrics_endpoint, name='metrics'),
]
