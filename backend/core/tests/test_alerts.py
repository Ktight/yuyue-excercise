"""Alert threshold helper tests."""

from django.test import override_settings

from core.alerts import check_and_emit_error_rate_alert, evaluate_error_rate_alert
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
    assert evaluate_error_rate_alert(min_requests=20, error_rate_threshold=0.05) is not None
    assert check_and_emit_error_rate_alert(
        min_requests=20,
        error_rate_threshold=0.05,
    )
    reset_metrics()
