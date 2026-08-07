"""Export a DSAR-style privacy pack for one user (no secrets)."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.accounts.privacy import build_user_privacy_pack
from apps.accounts.services import record_security_event


class Command(BaseCommand):
    help = 'Export a privacy pack JSON for a user (BE-SEC-03 drill).'

    def add_arguments(self, parser):
        parser.add_argument('--user-id', type=int, required=True)
        parser.add_argument(
            '--output',
            default='',
            help='Optional output path; defaults to stdout.',
        )
        parser.add_argument(
            '--actor-id',
            type=int,
            default=None,
            help='Optional operator user id for audit trail.',
        )

    def handle(self, *args, **options):
        try:
            user = User.objects.get(pk=options['user_id'])
        except User.DoesNotExist as exc:
            raise CommandError(f'User {options["user_id"]} not found.') from exc

        pack = build_user_privacy_pack(user)
        payload = json.dumps(pack, ensure_ascii=False, indent=2, default=str)

        output = options['output']
        if output:
            path = Path(output)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(payload + '\n', encoding='utf-8')
            self.stdout.write(self.style.SUCCESS(f'Wrote {path}'))
        else:
            self.stdout.write(payload)

        actor = None
        if options['actor_id'] is not None:
            try:
                actor = User.objects.get(pk=options['actor_id'])
            except User.DoesNotExist as exc:
                raise CommandError(
                    f'Actor {options["actor_id"]} not found.'
                ) from exc
            record_security_event(
                'user_privacy_export',
                request=type('R', (), {'request_id': ''})(),
                actor=actor,
                target=user,
                outcome='success',
                metadata={'fields': sorted(pack.keys())},
            )
