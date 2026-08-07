"""BE-INF-05 automated fault drill for metric alerts + webhook."""

from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.test import override_settings

from core.alerts import check_and_emit_metric_alerts, evaluate_error_rate_alert
from core.metrics import observe_request, reset_metrics


@override_settings(ALERT_WEBHOOK_URL='https://alerts.example.test/hook')
def test_fault_drill_emits_error_rate_alert_and_posts_webhook():
    reset_metrics()
    for _ in range(18):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=2,
        )
    for _ in range(2):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=500,
            duration_ms=2,
        )

    payload = evaluate_error_rate_alert(
        min_requests=20,
        error_rate_threshold=0.05,
    )
    assert payload is not None
    assert payload['alert'] == 'http_5xx_error_rate'

    mock_response = MagicMock()
    mock_response.read.return_value = b'ok'
    mock_response.__enter__.return_value = mock_response
    mock_response.__exit__.return_value = False

    with patch(
        'core.alerts.request.urlopen',
        return_value=mock_response,
    ) as urlopen:
        assert check_and_emit_metric_alerts(
            min_requests=20,
            error_rate_threshold=0.05,
            avg_ms_threshold=0,
        )
        assert urlopen.called
        req = urlopen.call_args.args[0]
        assert req.full_url == 'https://alerts.example.test/hook'
        body = urlopen.call_args.args[0].data.decode('utf-8')
        assert 'http_5xx_error_rate' in body
    reset_metrics()


@override_settings(ALERT_WEBHOOK_URL='')
def test_drill_metric_alerts_command_seeds_and_emits(capsys):
    reset_metrics()
    call_command(
        'drill_metric_alerts',
        requests=20,
        errors=2,
        min_requests=20,
        error_rate_threshold=0.05,
    )
    captured = capsys.readouterr().out
    assert 'emitted=True' in captured
    assert 'Drill alert emitted' in captured
