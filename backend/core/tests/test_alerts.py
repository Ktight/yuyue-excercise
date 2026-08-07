"""Alert threshold helper tests."""

from django.test import override_settings

from core.alerts import (
    check_and_emit_error_rate_alert,
    check_and_emit_metric_alerts,
    evaluate_error_rate_alert,
    evaluate_latency_alert,
)
from core.metrics import observe_request, reset_metrics


@override_settings(ALERT_WEBHOOK_URL='')
def test_error_rate_alert_triggers_above_threshold():
    reset_metrics()
    for _ in range(19):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=1,
        )
    observe_request(
        method='GET',
        path='/api/health/',
        status_code=500,
        duration_ms=1,
    )
    assert evaluate_error_rate_alert(
        min_requests=20,
        error_rate_threshold=0.05,
    ) is not None
    assert check_and_emit_error_rate_alert(
        min_requests=20,
        error_rate_threshold=0.05,
    )
    reset_metrics()


@override_settings(
    ALERT_WEBHOOK_URL='',
    ALERT_MIN_REQUESTS=10,
    ALERT_ERROR_RATE_THRESHOLD=0.5,
    ALERT_LATENCY_AVG_MS=0,
)
def test_error_rate_alert_uses_settings_defaults():
    reset_metrics()
    for _ in range(9):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=1,
        )
    observe_request(
        method='GET',
        path='/api/health/',
        status_code=500,
        duration_ms=1,
    )
    # 10% error rate is below settings threshold 0.5
    assert evaluate_error_rate_alert() is None
    reset_metrics()


@override_settings(ALERT_WEBHOOK_URL='', ALERT_LATENCY_AVG_MS=50)
def test_latency_alert_triggers_when_avg_exceeds_threshold():
    reset_metrics()
    for _ in range(20):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=100,
        )
    payload = evaluate_latency_alert(min_requests=20, avg_ms_threshold=50)
    assert payload is not None
    assert payload['alert'] == 'http_avg_latency_ms'
    assert check_and_emit_metric_alerts(
        min_requests=20,
        error_rate_threshold=1.0,
        avg_ms_threshold=50,
    )
    reset_metrics()


@override_settings(ALERT_WEBHOOK_URL='', ALERT_LATENCY_AVG_MS=0)
def test_latency_alert_disabled_when_threshold_zero():
    reset_metrics()
    for _ in range(20):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=500,
        )
    assert evaluate_latency_alert() is None
    reset_metrics()
