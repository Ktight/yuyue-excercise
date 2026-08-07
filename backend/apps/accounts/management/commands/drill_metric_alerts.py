"""Inject in-process fault metrics and evaluate alert emission (BE-INF-05)."""

from django.core.management.base import BaseCommand

from core.alerts import check_and_emit_metric_alerts, evaluate_error_rate_alert
from core.metrics import observe_request, reset_metrics, snapshot


class Command(BaseCommand):
    help = (
        'Fault-drill RED alerts in the current process: seed 5xx traffic, '
        'evaluate thresholds, optionally reset metrics afterward.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--requests', type=int, default=20)
        parser.add_argument('--errors', type=int, default=2)
        parser.add_argument('--min-requests', type=int, default=20)
        parser.add_argument(
            '--error-rate-threshold',
            type=float,
            default=0.05,
        )
        parser.add_argument(
            '--keep-metrics',
            action='store_true',
            help='Do not reset metrics after the drill.',
        )

    def handle(self, *args, **options):
        reset_metrics()
        total = max(options['requests'], 1)
        errors = max(0, min(options['errors'], total))
        oks = total - errors
        for _ in range(oks):
            observe_request(
                method='GET',
                path='/api/health/',
                status_code=200,
                duration_ms=5,
            )
        for _ in range(errors):
            observe_request(
                method='GET',
                path='/api/health/',
                status_code=500,
                duration_ms=5,
            )

        payload = evaluate_error_rate_alert(
            min_requests=options['min_requests'],
            error_rate_threshold=options['error_rate_threshold'],
        )
        emitted = check_and_emit_metric_alerts(
            min_requests=options['min_requests'],
            error_rate_threshold=options['error_rate_threshold'],
            avg_ms_threshold=0,
        )
        snap = snapshot()
        self.stdout.write(
            f'requests={total} errors={errors} '
            f'alert_payload={payload!r} emitted={emitted} '
            f'snapshot_errors={sum(i["count"] for i in snap["errors"])}'
        )
        if emitted:
            self.stdout.write(self.style.WARNING('Drill alert emitted.'))
        else:
            self.stdout.write(
                self.style.SUCCESS('Drill completed; no alert emitted.')
            )
        if not options['keep_metrics']:
            reset_metrics()
