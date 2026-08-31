import uuid

from django.db import migrations, models

import apps.venues.models


def populate_company_contract_fields(apps, schema_editor):
    Company = apps.get_model("venues", "Company")
    for company in Company.objects.all().iterator():
        company.registration_slug = f"company-{company.pk}-{uuid.uuid4().hex[:8]}"
        if company.status == "active" and company.first_activated_at is None:
            company.first_activated_at = company.created_at
        company.save(update_fields=["registration_slug", "first_activated_at"])


class Migration(migrations.Migration):
    dependencies = [("venues", "0003_company_store_room")]

    operations = [
        migrations.AddField(
            model_name="company",
            name="registration_slug",
            # SlugField enables db_index by default. This temporary nullable
            # field must not queue its own PostgreSQL pattern-ops index because
            # the later unique AlterField creates the final one. Otherwise a
            # fresh PostgreSQL migration emits the same *_like index twice.
            field=models.SlugField(
                blank=True,
                db_index=False,
                max_length=80,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="company",
            name="first_activated_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="store",
            name="weekly_business_hours",
            field=models.JSONField(default=apps.venues.models.default_weekly_business_hours, validators=[apps.venues.models.validate_weekly_business_hours]),
        ),
        migrations.RunPython(populate_company_contract_fields, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="company",
            name="registration_slug",
            field=models.SlugField(max_length=80, unique=True),
        ),
        migrations.AlterField(
            model_name="company",
            name="status",
            field=models.CharField(choices=[("active", "启用"), ("disabled", "停用")], default="disabled", max_length=16),
        ),
    ]
