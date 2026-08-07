"""Process durable background jobs from the database queue."""

from django.core.management.base import BaseCommand

from apps.jobs.services import process_due_jobs


class Command(BaseCommand):
    help = 'Claim and process due background jobs.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=20,
            help='Maximum jobs to process in this invocation.',
        )
        parser.add_argument(
            '--enqueue-maintenance',
            action='store_true',
            help=(
                'Also enqueue daily cleanup/purge jobs with '
                'date-scoped idempotency keys.'
            ),
        )

    def handle(self, *args, **options):
        succeeded, failed = process_due_jobs(
            limit=options['limit'],
            enqueue_maintenance=options['enqueue_maintenance'],
        )
        self.stdout.write(
            self.style.SUCCESS(
                f'Processed background jobs: succeeded={succeeded} failed={failed}'
            )
        )
