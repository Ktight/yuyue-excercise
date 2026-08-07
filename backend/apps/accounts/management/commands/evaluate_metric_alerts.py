"""Evaluate RED metric thresholds and emit alerts."""

from django.core.management.base import BaseCommand

from core.alerts import check_and_emit_error_rate_alert


class Command(BaseCommand):
    help = 'Evaluate in-process RED metrics and emit configured alerts.'

    def add_arguments(self, parser):
        parser.add_argument('--min-requests', type=int, default=20)
        parser.add_argument('--error-rate-threshold', type=float, default=0.05)

    def handle(self, *args, **options):
        emitted = check_and_emit_error_rate_alert(
            min_requests=options['min_requests'],
            error_rate_threshold=options['error_rate_threshold'],
        )
        if emitted:
            self.stdout.write(self.style.WARNING('Alert emitted.'))
        else:
            self.stdout.write(self.style.SUCCESS('No alert thresholds breached.'))
