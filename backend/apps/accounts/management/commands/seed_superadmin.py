import getpass

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import IntegrityError, transaction

from apps.accounts.models import UserAccount


class Command(BaseCommand):
    help = "Create a V2 platform super administrator."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--mobile",
            default="13900000000",
            help="Login mobile number (default: 13900000000).",
        )
        parser.add_argument(
            "--name",
            default="超级管理员",
            help="Display name (default: 超级管理员).",
        )

    def handle(self, *args, **options) -> None:
        password = getpass.getpass("Password: ")
        confirmation = getpass.getpass("Password (again): ")
        if not password:
            raise CommandError("Password cannot be empty.")
        if password != confirmation:
            raise CommandError("Passwords do not match.")
        try:
            with transaction.atomic():
                UserAccount.objects.create_user(
                    mobile=options["mobile"].strip(),
                    password=password,
                    name=options["name"].strip(),
                    platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
                    status=UserAccount.Status.ACTIVE,
                )
        except IntegrityError:
            raise CommandError("Super administrator mobile is already initialized.") from None
        self.stdout.write(self.style.SUCCESS("V2 super administrator created."))
