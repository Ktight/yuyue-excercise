"""Delete expired registration secrets and aged security audit records."""

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import SecurityAuditEvent, VerificationChallenge


class Command(BaseCommand):
    help = 'Purge expired verification secrets and audit rows past retention.'

    def add_arguments(self, parser):
        parser.add_argument('--audit-days', type=int, default=365)

    def handle(self, *args, **options):
        audit_days = options['audit_days']
        if audit_days < 30:
            raise CommandError('--audit-days must be at least 30.')
        now = timezone.now()
        expired = VerificationChallenge.objects.filter(
            Q(token_expires_at__lt=now)
            | Q(token_expires_at__isnull=True, expires_at__lt=now)
        )
        challenge_count, _ = expired.delete()
        audit_count, _ = SecurityAuditEvent.objects.filter(
            created_at__lt=now - timedelta(days=audit_days)
        ).delete()
        self.stdout.write(
            self.style.SUCCESS(
                f'purged_challenges={challenge_count} '
                f'purged_audit_events={audit_count}'
            )
        )
