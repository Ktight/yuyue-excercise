import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0003_v2_identity_scope"),
        ("people", "0002_member_registration_application"),
        ("venues", "0003_company_store_room"),
    ]

    operations = [
        migrations.CreateModel(
            name="StudentProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("gender", models.CharField(choices=[("unspecified", "未说明"), ("female", "女"), ("male", "男"), ("other", "其他")], default="unspecified", max_length=16)),
                ("birth_date", models.DateField(blank=True, null=True)),
                ("emergency_contact", models.CharField(blank=True, default="", max_length=200)),
                ("health_notes", models.TextField(blank=True, default="")),
                ("injury_history", models.TextField(blank=True, default="")),
                ("contraindications", models.TextField(blank=True, default="")),
                ("training_goal", models.CharField(blank=True, default="", max_length=500)),
                ("preferred_style", models.CharField(blank=True, default="", max_length=200)),
                ("status", models.CharField(choices=[("active", "正常"), ("disabled", "停用")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("account", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="student_profile", to=settings.AUTH_USER_MODEL)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="student_profiles", to="venues.company")),
                ("home_store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="student_profiles", to="venues.store")),
                ("primary_trainer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="primary_students", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["company", "home_store", "status"], name="people_student_scope_idx"),
                    models.Index(fields=["company", "primary_trainer", "status"], name="people_student_trainer_idx"),
                ],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(gender__in=["unspecified", "female", "male", "other"]), name="people_student_gender_valid"),
                    models.CheckConstraint(condition=models.Q(status__in=["active", "disabled"]), name="people_student_status_valid"),
                ],
            },
        ),
        migrations.CreateModel(
            name="MembershipEntitlement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("count", "次卡"), ("month", "月卡"), ("quarter", "季卡"), ("year", "年卡"), ("stored_value", "储值卡")], max_length=20)),
                ("starts_on", models.DateField()),
                ("expires_on", models.DateField()),
                ("balance", models.PositiveBigIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="membership_entitlements", to="venues.company")),
                ("student", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="membership_entitlement", to="people.studentprofile")),
            ],
            options={
                "indexes": [models.Index(fields=["company", "expires_on"], name="people_entitlement_exp_idx")],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(starts_on__lte=models.F("expires_on")), name="people_entitlement_date_order"),
                    models.CheckConstraint(condition=models.Q(kind__in=["count", "month", "quarter", "year", "stored_value"]), name="people_entitlement_kind_valid"),
                    models.CheckConstraint(condition=models.Q(balance__gte=0), name="people_entitlement_balance_nonnegative"),
                    models.CheckConstraint(condition=(models.Q(kind__in=["count", "stored_value"]) | models.Q(kind__in=["month", "quarter", "year"], balance=0)), name="people_entitlement_period_balance_zero"),
                ],
            },
        ),
    ]
