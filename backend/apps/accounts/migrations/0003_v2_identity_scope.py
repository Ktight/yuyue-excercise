from datetime import date

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def assign_v2_identity(apps, schema_editor):
    UserAccount = apps.get_model("accounts", "UserAccount")
    AccountRole = apps.get_model("accounts", "AccountRole")
    Company = apps.get_model("venues", "Company")
    Store = apps.get_model("venues", "Store")

    legacy_company = None
    legacy_store = None
    role_map = {"coach": "trainer", "member": "student"}
    for account in UserAccount.objects.all().order_by("id"):
        codes = set(AccountRole.objects.filter(account_id=account.id).values_list("role__code", flat=True))
        if "owner" in codes:
            account.platform_role = "super_admin"
            account.company_id = None
            account.primary_store_id = None
        elif not codes:
            account.platform_role = None
            account.company_id = None
            account.primary_store_id = None
        else:
            if legacy_company is None:
                legacy_company, _ = Company.objects.get_or_create(
                    name="Legacy V1",
                    defaults={
                        "contact_name": "待补充",
                        "contact_mobile": "待补充",
                        "contract_starts_on": date(2000, 1, 1),
                        "contract_ends_on": date(2099, 12, 31),
                        "status": "active",
                    },
                )
                legacy_store, _ = Store.objects.get_or_create(
                    company_id=legacy_company.id,
                    name="Legacy V1",
                    defaults={"address": "待补充", "status": "active"},
                )
            account.platform_role = "trainer" if "coach" in codes else role_map.get(next(iter(codes)), "student")
            account.company_id = legacy_company.id
            account.primary_store_id = legacy_store.id
        account.save(update_fields=["platform_role", "company", "primary_store"])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_seed_roles"),
        ("venues", "0003_company_store_room"),
    ]

    operations = [
        migrations.AddField(model_name="useraccount", name="name", field=models.CharField(blank=True, default="", max_length=100)),
        migrations.AddField(model_name="useraccount", name="avatar", field=models.CharField(blank=True, default="", max_length=1024)),
        migrations.AddField(
            model_name="useraccount",
            name="platform_role",
            field=models.CharField(blank=True, choices=[("super_admin", "超级管理员"), ("company_admin", "公司管理员"), ("store_manager", "门店经理"), ("trainer", "训练师"), ("student", "学员")], default=None, max_length=24, null=True),
        ),
        migrations.AddField(
            model_name="useraccount",
            name="company",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="accounts", to="venues.company"),
        ),
        migrations.AddField(
            model_name="useraccount",
            name="primary_store",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="primary_accounts", to="venues.store"),
        ),
        migrations.RunPython(assign_v2_identity, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="useraccount",
            constraint=models.CheckConstraint(condition=(models.Q(platform_role__isnull=True) | models.Q(platform_role__in=["super_admin", "company_admin", "store_manager", "trainer", "student"])), name="accounts_platform_role_valid"),
        ),
        migrations.AddConstraint(
            model_name="useraccount",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(platform_role__isnull=True, company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role="super_admin", company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role__in=["company_admin", "trainer", "student"], company__isnull=False)
                    | models.Q(platform_role="store_manager", company__isnull=False, primary_store__isnull=False)
                ),
                name="accounts_role_tenant_scope_valid",
            ),
        ),
        migrations.AddIndex(model_name="useraccount", index=models.Index(fields=["company", "platform_role", "status"], name="accounts_tenant_role_idx")),
    ]
