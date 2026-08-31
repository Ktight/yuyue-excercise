from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0005_v2_course_delivery"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="coursetemplate",
            name="scheduling_private_template_capacity_one",
        ),
        migrations.AddConstraint(
            model_name="coursetemplate",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(category="private", default_capacity=1)
                    | models.Q(category__in=["small_group", "group"], default_capacity__gt=1)
                ),
                name="scheduling_template_category_capacity",
            ),
        ),
        migrations.AddConstraint(
            model_name="coursetemplate",
            constraint=models.CheckConstraint(
                condition=models.Q(category__in=["private", "small_group", "group"]),
                name="scheduling_template_category_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="coursetemplate",
            constraint=models.CheckConstraint(
                condition=models.Q(difficulty__in=["beginner", "intermediate", "advanced"]),
                name="scheduling_template_difficulty_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="coursetemplate",
            constraint=models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="scheduling_template_status_valid",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="courseschedule",
            name="scheduling_v2_cancel_fields",
        ),
        migrations.AddConstraint(
            model_name="courseschedule",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)
                    | models.Q(
                        status__in=["draft", "published", "completed"],
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                        cancellation_reason="",
                    )
                ),
                name="scheduling_v2_cancel_fields",
            ),
        ),
        migrations.AddConstraint(
            model_name="courseschedule",
            constraint=models.CheckConstraint(
                condition=models.Q(status__in=["draft", "published", "cancelled", "completed"]),
                name="scheduling_v2_schedule_status_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="courseschedule",
            constraint=models.CheckConstraint(
                condition=models.Q(category_snapshot__in=["private", "small_group", "group"]),
                name="scheduling_v2_schedule_category_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="courseschedule",
            constraint=models.CheckConstraint(
                condition=models.Q(creation_mode__in=["single", "recurring"]),
                name="scheduling_v2_creation_mode_valid",
            ),
        ),
        migrations.AddConstraint(
            model_name="courseschedule",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(category_snapshot="private", capacity=1)
                    | models.Q(category_snapshot__in=["small_group", "group"], capacity__gt=1)
                ),
                name="scheduling_v2_category_capacity",
            ),
        ),
    ]
