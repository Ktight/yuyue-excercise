"""Alert hooks for RED metrics thresholds."""

from __future__ import annotations

import logging
from urllib import error, request

from django.conf import settings

from core.metrics import snapshot


logger = logging.getLogger('yuyuelian.alerts')


def evaluate_error_rate_alert(*, min_requests=20, error_rate_threshold=0.05):
    """Return alert payload when 5xx share exceeds threshold, else None."""
    data = snapshot()
    request_count = sum(item['count'] for item in data['requests'])
    error_count = sum(item['count'] for item in data['errors'])
    if request_count < min_requests:
        return None
    rate = error_count / request_count if request_count else 0
    if rate < error_rate_threshold:
        return None
    return {
        'alert': 'http_5xx_error_rate',
        'request_count': request_count,
        'error_count': error_count,
        'error_rate': round(rate, 4),
        'threshold': error_rate_threshold,
    }


def emit_alert(payload):
    """Log and optionally POST alert payload to a configured webhook."""
    if not payload:
        return False
    logger.warning('alert_triggered', extra={'alert_payload': payload})
    webhook = getattr(settings, 'ALERT_WEBHOOK_URL', '').strip()
    if not webhook:
        return True
    body = (
        '{"alert":"%(alert)s","error_rate":%(error_rate)s,'
        '"request_count":%(request_count)s,"error_count":%(error_count)s}'
        % payload
    ).encode('utf-8')
    req = request.Request(
        webhook,
        data=body,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with request.urlopen(req, timeout=3) as response:  # noqa: S310 - operator webhook
            response.read()
    except error.URLError:
        logger.exception('alert_webhook_failed')
        return False
    return True


def check_and_emit_error_rate_alert(**kwargs):
    return emit_alert(evaluate_error_rate_alert(**kwargs))
