"""Alert hooks for RED metrics thresholds."""

from __future__ import annotations

import json
import logging
from urllib import error, request

from django.conf import settings

from core.metrics import snapshot


logger = logging.getLogger('yuyuelian.alerts')


def _setting_int(name, default):
    return int(getattr(settings, name, default))


def _setting_float(name, default):
    return float(getattr(settings, name, default))


def evaluate_error_rate_alert(*, min_requests=None, error_rate_threshold=None):
    """Return alert payload when 5xx share exceeds threshold, else None."""
    if min_requests is None:
        min_requests = _setting_int('ALERT_MIN_REQUESTS', 20)
    if error_rate_threshold is None:
        error_rate_threshold = _setting_float('ALERT_ERROR_RATE_THRESHOLD', 0.05)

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


def evaluate_latency_alert(*, min_requests=None, avg_ms_threshold=None):
    """Return alert payload when overall avg latency exceeds threshold."""
    if min_requests is None:
        min_requests = _setting_int('ALERT_MIN_REQUESTS', 20)
    if avg_ms_threshold is None:
        avg_ms_threshold = _setting_float('ALERT_LATENCY_AVG_MS', 0)
    if avg_ms_threshold <= 0:
        return None

    data = snapshot()
    total_count = sum(item['count'] for item in data['durations'])
    if total_count < min_requests:
        return None
    total_sum = sum(item['sum_ms'] for item in data['durations'])
    avg_ms = total_sum / total_count if total_count else 0
    if avg_ms < avg_ms_threshold:
        return None
    return {
        'alert': 'http_avg_latency_ms',
        'request_count': total_count,
        'avg_ms': round(avg_ms, 3),
        'threshold': avg_ms_threshold,
    }


def emit_alert(payload):
    """Log and optionally POST alert payload to a configured webhook."""
    if not payload:
        return False
    logger.warning('alert_triggered', extra={'alert_payload': payload})
    webhook = getattr(settings, 'ALERT_WEBHOOK_URL', '').strip()
    if not webhook:
        return True
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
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


def check_and_emit_metric_alerts(
    *,
    min_requests=None,
    error_rate_threshold=None,
    avg_ms_threshold=None,
):
    """Evaluate configured RED thresholds and emit any breached alerts."""
    payloads = [
        evaluate_error_rate_alert(
            min_requests=min_requests,
            error_rate_threshold=error_rate_threshold,
        ),
        evaluate_latency_alert(
            min_requests=min_requests,
            avg_ms_threshold=avg_ms_threshold,
        ),
    ]
    emitted = False
    for payload in payloads:
        if payload and emit_alert(payload):
            emitted = True
    return emitted
