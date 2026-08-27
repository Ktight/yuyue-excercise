from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from application.media_storage_workflows import retry_due_media_storage_operations


class Command(BaseCommand):
    help = "Retry a finite batch of persistent media storage operations."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=20)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if batch_size <= 0:
            raise CommandError("--batch-size must be positive")
        if not settings.MEDIA_STORAGE.enabled:
            raise CommandError("Media storage is not configured")
        from infrastructure.storage.s3 import S3FileStorage

        results = retry_due_media_storage_operations(
            storage=S3FileStorage(settings.MEDIA_STORAGE),
            batch_size=batch_size,
        )
        failed = sum(result.status == "failed" for result in results)
        self.stdout.write(
            f"claimed={len(results)} completed={len(results) - failed} failed={failed}"
        )
        if failed:
            raise CommandError("One or more media storage operations failed")
