"""Anonymize a user account while retaining financial/audit evidence."""

import json

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.accounts.privacy import anonymize_user_account


class Command(BaseCommand):
    help = (
        'Deactivate and scrub PII for a user (BE-SEC-03). '
        'Membership ledger and security audit are retained.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--user-id', type=int, required=True)
        parser.add_argument(
            '--actor-id',
            type=int,
            default=None,
            help='Optional operator user id for audit trail.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview changes without writing.',
        )
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Required to apply anonymization (unless --dry-run).',
        )

    def handle(self, *args, **options):
        try:
            user = User.objects.get(pk=options['user_id'])
        except User.DoesNotExist as exc:
            raise CommandError(f'User {options["user_id"]} not found.') from exc

        dry_run = bool(options['dry_run'])
        if not dry_run and not options['confirm']:
            raise CommandError(
                'Refusing to anonymize without --confirm '
                '(or pass --dry-run).'
            )

        actor = None
        if options['actor_id'] is not None:
            try:
                actor = User.objects.get(pk=options['actor_id'])
            except User.DoesNotExist as exc:
                raise CommandError(
                    f'Actor {options["actor_id"]} not found.'
                ) from exc

        summary = anonymize_user_account(
            user,
            actor=actor,
            dry_run=dry_run,
        )
        self.stdout.write(
            json.dumps(summary, ensure_ascii=False, indent=2, default=str)
        )
        if dry_run:
            self.stdout.write(self.style.WARNING('dry_run=true; no writes'))
        else:
            self.stdout.write(self.style.SUCCESS('User anonymized.'))
