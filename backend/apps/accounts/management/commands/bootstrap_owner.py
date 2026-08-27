import getpass

from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.accounts.bootstrap import OwnerAlreadyInitialized, create_initial_owner


class Command(BaseCommand):
    help = "Create the first owner account during deployment initialization."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--mobile",
            required=True,
            help="Login mobile number for the first owner account.",
        )

    def handle(self, *args, **options) -> None:
        password = getpass.getpass("Password: ")
        confirmation = getpass.getpass("Password (again): ")
        if not password:
            raise CommandError("Password cannot be empty.")
        if password != confirmation:
            raise CommandError("Passwords do not match.")

        try:
            create_initial_owner(mobile=options["mobile"], password=password)
        except OwnerAlreadyInitialized:
            raise CommandError("Owner bootstrap is already initialized.") from None
        self.stdout.write(self.style.SUCCESS("Initial owner account created."))
