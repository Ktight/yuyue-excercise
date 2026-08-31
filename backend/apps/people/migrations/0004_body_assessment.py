import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("people", "0003_v2_student_membership")]

    operations = [
        migrations.CreateModel(
            name="BodyAssessment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("assess_date", models.DateField()),
                ("height", models.FloatField(blank=True, null=True)),
                ("weight", models.FloatField(blank=True, null=True)),
                ("posture_spine", models.CharField(blank=True, default="", max_length=100)),
                ("posture_pelvis", models.CharField(blank=True, default="", max_length=100)),
                ("posture_shoulder", models.CharField(blank=True, default="", max_length=100)),
                ("flexibility_score", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("core_strength_score", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("photos", models.JSONField(blank=True, default=list)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="assessments", to="people.studentprofile")),
            ],
            options={
                "ordering": ["-assess_date", "-id"],
                "indexes": [models.Index(fields=["student", "-assess_date"], name="people_assessment_date_idx")],
                "constraints": [
                    models.UniqueConstraint(fields=("student", "assess_date"), name="people_assessment_student_date_uniq"),
                    models.CheckConstraint(condition=models.Q(("height__isnull", True), ("height__gt", 0), _connector="OR"), name="people_assessment_height_positive"),
                    models.CheckConstraint(condition=models.Q(("weight__isnull", True), ("weight__gt", 0), _connector="OR"), name="people_assessment_weight_positive"),
                    models.CheckConstraint(condition=models.Q(("flexibility_score__isnull", True), ("flexibility_score__range", (1, 10)), _connector="OR"), name="people_assessment_flexibility_range"),
                    models.CheckConstraint(condition=models.Q(("core_strength_score__isnull", True), ("core_strength_score__range", (1, 10)), _connector="OR"), name="people_assessment_core_range"),
                ],
            },
        ),
    ]
