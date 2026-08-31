import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("venues", "0002_venue_image")]

    operations = [
        migrations.CreateModel(
            name="Company",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200, unique=True)),
                ("contact_name", models.CharField(max_length=100)),
                ("contact_mobile", models.CharField(max_length=32)),
                ("contract_starts_on", models.DateField()),
                ("contract_ends_on", models.DateField()),
                ("status", models.CharField(choices=[("active", "启用"), ("disabled", "停用")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(condition=models.Q(contract_starts_on__lte=models.F("contract_ends_on")), name="venues_company_contract_order"),
                    models.CheckConstraint(condition=models.Q(status__in=["active", "disabled"]), name="venues_company_status_valid"),
                ]
            },
        ),
        migrations.CreateModel(
            name="Store",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200)),
                ("address", models.CharField(max_length=500)),
                ("contact_mobile", models.CharField(blank=True, default="", max_length=32)),
                ("business_hours", models.CharField(blank=True, default="", max_length=200)),
                ("status", models.CharField(choices=[("active", "启用"), ("disabled", "停用")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="stores", to="venues.company")),
            ],
            options={
                "indexes": [models.Index(fields=["company", "status"], name="venues_store_tenant_idx")],
                "constraints": [
                    models.UniqueConstraint(fields=("company", "name"), name="venues_store_company_name_uniq"),
                    models.CheckConstraint(condition=models.Q(status__in=["active", "disabled"]), name="venues_store_status_valid"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Room",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=200)),
                ("capacity", models.PositiveIntegerField()),
                ("facilities", models.JSONField(blank=True, default=list)),
                ("status", models.CharField(choices=[("active", "启用"), ("disabled", "停用")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rooms", to="venues.store")),
            ],
            options={
                "indexes": [models.Index(fields=["store", "status"], name="venues_room_store_idx")],
                "constraints": [
                    models.UniqueConstraint(fields=("store", "name"), name="venues_room_store_name_uniq"),
                    models.CheckConstraint(condition=models.Q(capacity__gt=0), name="venues_room_capacity_positive"),
                    models.CheckConstraint(condition=models.Q(status__in=["active", "disabled"]), name="venues_room_status_valid"),
                ],
            },
        ),
    ]
