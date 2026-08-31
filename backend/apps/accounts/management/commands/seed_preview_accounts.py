import json
import os
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.people.models import (
    MembershipEntitlement,
    MembershipEntitlementChange,
    StudentProfile,
)
from apps.venues.models import Company, Store, default_weekly_business_hours


PREVIEW_SLUG = "newyoga-local-preview"
PREVIEW_MOBILES = {
    UserAccount.PlatformRole.SUPER_ADMIN: "13910000001",
    UserAccount.PlatformRole.COMPANY_ADMIN: "13910000002",
    UserAccount.PlatformRole.STORE_MANAGER: "13910000003",
    UserAccount.PlatformRole.TRAINER: "13910000004",
    UserAccount.PlatformRole.STUDENT: "13910000005",
}
PREVIEW_NAMES = {
    UserAccount.PlatformRole.SUPER_ADMIN: "本地预览·超级管理员",
    UserAccount.PlatformRole.COMPANY_ADMIN: "本地预览·公司管理员",
    UserAccount.PlatformRole.STORE_MANAGER: "本地预览·门店经理",
    UserAccount.PlatformRole.TRAINER: "本地预览·训练师",
    UserAccount.PlatformRole.STUDENT: "本地预览·学员",
}


class Command(BaseCommand):
    help = "Idempotently create five V2 preview identities in an explicitly approved local database."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--rotate-password",
            action="store_true",
            help="Generate a new one-time password for existing preview identities too.",
        )
        parser.add_argument(
            "--isolated-e2e",
            action="store_true",
            help=(
                "Allow the seed in an otherwise empty PostgreSQL database only when "
                "NEWYOGA_STRICT_E2E_SEED=1 is also set."
            ),
        )

    def handle(self, *args, **options) -> None:
        isolated_e2e = bool(options["isolated_e2e"])
        local_sqlite = settings.DEBUG and connection.vendor == "sqlite"
        explicitly_approved_e2e = (
            isolated_e2e
            and connection.vendor == "postgresql"
            and os.environ.get("NEWYOGA_STRICT_E2E_SEED") == "1"
        )
        if not local_sqlite and not explicitly_approved_e2e:
            raise CommandError(
                "This command is restricted to a DEBUG SQLite database, or an explicitly "
                "approved isolated PostgreSQL E2E database."
            )
        if explicitly_approved_e2e:
            unexpected_accounts = UserAccount.objects.exclude(
                mobile__in=PREVIEW_MOBILES.values(),
            ).exists()
            unexpected_companies = Company.objects.exclude(
                registration_slug__in=[PREVIEW_SLUG, "strict-e2e-public"],
            ).exists()
            if unexpected_accounts or unexpected_companies:
                raise CommandError(
                    "The PostgreSQL database contains non-E2E identities; refusing to seed it."
                )

        generated_password = f"{secrets.token_urlsafe(18)}Aa7!"
        created_roles: set[str] = set()
        rotate_password = bool(options["rotate_password"])
        today = timezone.localdate()

        with transaction.atomic():
            company, _ = Company.objects.get_or_create(
                registration_slug=PREVIEW_SLUG,
                defaults={
                    "name": "NewYoga 本地预览公司",
                    "contact_name": "本地预览",
                    "contact_mobile": "13910000002",
                    "contract_starts_on": today - timedelta(days=30),
                    "contract_ends_on": today + timedelta(days=365),
                    "status": Company.Status.DISABLED,
                },
            )
            company.name = "NewYoga 本地预览公司"
            company.contact_name = "本地预览"
            company.contact_mobile = "13910000002"
            company.contract_starts_on = today - timedelta(days=30)
            company.contract_ends_on = today + timedelta(days=365)
            company.save()

            store, _ = Store.objects.get_or_create(
                company=company,
                name="本地预览门店",
                defaults={
                    "address": "仅用于本机预览",
                    "contact_mobile": "13910000003",
                    "weekly_business_hours": default_weekly_business_hours(),
                    "status": Store.Status.ACTIVE,
                },
            )
            store.address = "仅用于本机预览"
            store.contact_mobile = "13910000003"
            store.status = Store.Status.ACTIVE
            store.full_clean()
            store.save()

            accounts: dict[str, UserAccount] = {}
            for role in UserAccount.PlatformRole.values:
                company_scope = None if role == UserAccount.PlatformRole.SUPER_ADMIN else company
                store_scope = store if role in [
                    UserAccount.PlatformRole.STORE_MANAGER,
                    UserAccount.PlatformRole.STUDENT,
                ] else None
                account = UserAccount.objects.filter(mobile=PREVIEW_MOBILES[role]).first()
                if account is not None and (
                    account.platform_role != role
                    or account.company_id != (company_scope.id if company_scope else None)
                    or account.primary_store_id != (store_scope.id if store_scope else None)
                ):
                    raise CommandError(
                        f"Preview mobile {PREVIEW_MOBILES[role]} already belongs to a different identity."
                    )
                if account is None:
                    account = UserAccount(
                        mobile=PREVIEW_MOBILES[role],
                        platform_role=role,
                        company=company_scope,
                        primary_store=store_scope,
                    )
                    created_roles.add(role)
                account.name = PREVIEW_NAMES[role]
                account.status = UserAccount.Status.ACTIVE
                if role in created_roles or rotate_password:
                    account.set_password(generated_password)
                account.full_clean(validate_unique=False)
                account.save()
                accounts[role] = account

            company.status = Company.Status.ACTIVE
            company.save(update_fields=["status", "first_activated_at", "updated_at"])

            student_account = accounts[UserAccount.PlatformRole.STUDENT]
            trainer_account = accounts[UserAccount.PlatformRole.TRAINER]
            student, student_created = StudentProfile.objects.get_or_create(
                account=student_account,
                defaults={
                    "company": company,
                    "home_store": store,
                    "primary_trainer": trainer_account,
                    "training_goal": "本地预览训练目标",
                },
            )
            if not student_created and (
                student.company_id != company.id or student.home_store_id != store.id
            ):
                raise CommandError("The preview student account is bound to an unexpected profile.")
            student.primary_trainer = trainer_account
            student.status = StudentProfile.Status.ACTIVE
            student.full_clean()
            student.save()

            entitlement, entitlement_created = MembershipEntitlement.objects.get_or_create(
                student=student,
                defaults={
                    "company": company,
                    "kind": MembershipEntitlement.Kind.COUNT,
                    "starts_on": today - timedelta(days=30),
                    "expires_on": today + timedelta(days=365),
                    "balance": 20,
                },
            )
            if entitlement.company_id != company.id:
                raise CommandError("The preview student entitlement belongs to an unexpected company.")
            if entitlement_created:
                MembershipEntitlementChange.objects.create(
                    company=company,
                    entitlement=entitlement,
                    kind=MembershipEntitlementChange.Kind.CREATE,
                    before_snapshot=None,
                    after_snapshot={
                        "kind": entitlement.kind,
                        "starts_on": entitlement.starts_on.isoformat(),
                        "expires_on": entitlement.expires_on.isoformat(),
                        "balance": entitlement.balance,
                    },
                    reason="本地预览账号初始化。",
                    actor=accounts[UserAccount.PlatformRole.COMPANY_ADMIN],
                )

        credentials = [
            {
                "role": role,
                "mobile": PREVIEW_MOBILES[role],
                "password": generated_password if role in created_roles or rotate_password else None,
            }
            for role in UserAccount.PlatformRole.values
        ]
        self.stdout.write(json.dumps({
            "environment": "isolated-postgresql-e2e" if explicitly_approved_e2e else "local-preview-only",
            "company_registration_slug": PREVIEW_SLUG,
            "credentials": credentials,
            "note": "null passwords were not changed; use --rotate-password to issue a new local preview password.",
        }, ensure_ascii=False, indent=2))
