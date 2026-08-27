# Generated for the backend V1 scheduling persistence boundary.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("people", "0001_initial"),
        ("venues", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Course",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                (
                    "schedule_status",
                    models.CharField(
                        choices=[("scheduled", "正常"), ("cancelled", "已取消")],
                        default="scheduled",
                        max_length=16,
                    ),
                ),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("cancellation_reason", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "cancelled_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="cancelled_courses",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "coach",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="courses",
                        to="people.coach",
                    ),
                ),
                (
                    "member",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="courses",
                        to="people.member",
                    ),
                ),
                (
                    "venue",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="courses",
                        to="venues.venue",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["coach", "schedule_status", "starts_at"],
                        name="sched_course_coach_time_idx",
                    ),
                    models.Index(
                        fields=["member", "schedule_status", "starts_at"],
                        name="sched_course_member_time_idx",
                    ),
                    models.Index(
                        fields=["venue", "schedule_status", "starts_at"],
                        name="sched_course_venue_time_idx",
                    ),
                    models.Index(
                        fields=["member", "-starts_at"],
                        name="sched_course_member_hist_idx",
                    ),
                ],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(starts_at__lt=models.F("ends_at")),
                        name="scheduling_course_time_order",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            schedule_status__in=["scheduled", "cancelled"]
                        ),
                        name="scheduling_course_status_valid",
                    ),
                    models.CheckConstraint(
                        condition=(
                            ~models.Q(
                                schedule_status__in=["scheduled", "cancelled"]
                            )
                            | models.Q(
                                schedule_status="scheduled",
                                cancelled_at__isnull=True,
                                cancelled_by__isnull=True,
                                cancellation_reason="",
                            )
                            | models.Q(
                                schedule_status="cancelled",
                                cancelled_at__isnull=False,
                                cancelled_by__isnull=False,
                            )
                        ),
                        name="scheduling_course_cancel_fields",
                    ),
                ],
            },
        ),
    ]
