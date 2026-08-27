from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CourseMedia",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("media_type", models.CharField(choices=[("image", "图片"), ("video", "视频")], max_length=16)),
                ("storage_key", models.CharField(max_length=255, unique=True)),
                ("original_filename", models.CharField(max_length=255)),
                ("file_size", models.PositiveBigIntegerField()),
                ("sort_order", models.PositiveBigIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("course", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="media_items", to="scheduling.course")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="uploaded_course_media", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "indexes": [models.Index(fields=["course", "sort_order", "created_at", "id"], name="sched_media_course_order_idx")],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(("media_type__in", ["image", "video"])), name="scheduling_media_type_valid"),
                    models.CheckConstraint(condition=models.Q(("file_size__gte", 0)), name="scheduling_media_size_nonnegative"),
                    models.CheckConstraint(condition=models.Q(("sort_order__gte", 0)), name="scheduling_media_order_nonnegative"),
                ],
            },
        ),
    ]
