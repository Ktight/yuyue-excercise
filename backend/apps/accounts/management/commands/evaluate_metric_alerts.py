"""Evaluate RED metric thresholds and emit alerts."""

from django.conf import settings
from django.core.management.base import BaseCommand

from core.alerts import check_and_emit_metric_alerts


class Command(BaseCommand):
    help = 'Evaluate in-process RED metrics and emit configured alerts.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--min-requests',
            type=int,
            default=None,
            help='Override ALERT_MIN_REQUESTS.',
        )
        parser.add_argument(
            '--error-rate-threshold',
            type=float,
            default=None,
            help='Override ALERT_ERROR_RATE_THRESHOLD.',
        )
        parser.add_argument(
            '--avg-ms-threshold',
            type=float,
            default=None,
            help='Override ALERT_LATENCY_AVG_MS (0 disables latency alert).',
        )

    def handle(self, *args, **options):
        min_requests = options['min_requests']
        if min_requests is None:
            min_requests = int(getattr(settings, 'ALERT_MIN_REQUESTS', 20))
        error_rate_threshold = options['error_rate_threshold']
        if error_rate_threshold is None:
            error_rate_threshold = float(
                getattr(settings, 'ALERT_ERROR_RATE_THRESHOLD', 0.05)
            )
        avg_ms_threshold = options['avg_ms_threshold']
        if avg_ms_threshold is None:
            avg_ms_threshold = float(
                getattr(settings, 'ALERT_LATENCY_AVG_MS', 0)
            )

        emitted = check_and_emit_metric_alerts(
            min_requests=min_requests,
            error_rate_threshold=error_rate_threshold,
            avg_ms_threshold=avg_ms_threshold,
        )
        if emitted:
            self.stdout.write(self.style.WARNING('Alert emitted.'))
        else:
            self.stdout.write(
                self.style.SUCCESS('No alert thresholds breached.')
            )
