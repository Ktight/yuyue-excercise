from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_v2_identity_scope"),
        ("venues", "0004_frozen_organization_contract"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="useraccount",
            name="accounts_role_tenant_scope_valid",
        ),
        migrations.AddConstraint(
            model_name="useraccount",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(platform_role__isnull=True, company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role="super_admin", company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role="company_admin", company__isnull=False, primary_store__isnull=True)
                    | models.Q(platform_role="trainer", company__isnull=False)
                    | models.Q(platform_role="store_manager", company__isnull=False, primary_store__isnull=False)
                    | models.Q(platform_role="student", company__isnull=False, primary_store__isnull=False)
                ),
                name="accounts_role_tenant_scope_valid",
            ),
        ),
    ]
