import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def populate_assessment_ownership(apps, schema_editor):
    BodyAssessment = apps.get_model("people", "BodyAssessment")
    UserAccount = apps.get_model("accounts", "UserAccount")
    for assessment in BodyAssessment.objects.select_related("student").all().iterator():
        student = assessment.student
        recorder_id = student.primary_trainer_id
        if recorder_id is None:
            recorder_id = UserAccount.objects.filter(
                company_id=student.company_id,
                platform_role="company_admin",
                status="active",
            ).values_list("id", flat=True).first()
        if recorder_id is None:
            recorder_id = UserAccount.objects.filter(
                platform_role="super_admin", status="active",
            ).values_list("id", flat=True).first()
        if recorder_id is None:
            recorder_id = student.account_id
        assessment.company_id = student.company_id
        assessment.recorder_id = recorder_id
        assessment.save(update_fields=["company", "recorder"])


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0004_frozen_primary_store_scope"),
        ("people", "0004_body_assessment"),
        ("venues", "0004_frozen_organization_contract"),
    ]

    operations = [
        migrations.AddField(
            model_name="bodyassessment",
            name="company",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="body_assessments", to="venues.company"),
        ),
        migrations.AddField(
            model_name="bodyassessment",
            name="recorder",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="recorded_body_assessments", to=settings.AUTH_USER_MODEL),
        ),
        migrations.RunPython(populate_assessment_ownership, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="bodyassessment",
            name="company",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="body_assessments", to="venues.company"),
        ),
        migrations.AlterField(
            model_name="bodyassessment",
            name="recorder",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="recorded_body_assessments", to=settings.AUTH_USER_MODEL),
        ),
        migrations.CreateModel(
            name="MembershipEntitlementChange",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("create", "新建"), ("renew", "续期"), ("replace", "换卡"), ("balance_correction", "余额更正"), ("attendance_deduction", "签到扣减"), ("attendance_correction", "签到更正")], max_length=32)),
                ("before_snapshot", models.JSONField(blank=True, null=True)),
                ("after_snapshot", models.JSONField()),
                ("reason", models.TextField()),
                ("operated_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="membership_changes", to=settings.AUTH_USER_MODEL)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="membership_changes", to="venues.company")),
                ("entitlement", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="changes", to="people.membershipentitlement")),
            ],
            options={
                "ordering": ["operated_at", "id"],
                "indexes": [models.Index(fields=["company", "entitlement", "operated_at"], name="people_member_change_idx")],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(kind__in=["create", "renew", "replace", "balance_correction", "attendance_deduction", "attendance_correction"]), name="people_membership_change_kind_valid"),
                    models.CheckConstraint(condition=~models.Q(reason=""), name="people_membership_change_reason_nonempty"),
                ],
            },
        ),
    ]
