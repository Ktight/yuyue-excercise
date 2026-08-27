import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("training", "0002_training_records_media")]

    operations = [
        migrations.AddField(
            model_name="trainingrecordmedia",
            name="storage_state",
            field=models.CharField(
                choices=[("ready", "可用"), ("pending_delete", "等待删除")],
                default="ready",
                max_length=16,
            ),
        ),
        migrations.AddConstraint(
            model_name="trainingrecordmedia",
            constraint=models.CheckConstraint(
                condition=models.Q(storage_state__in=["ready", "pending_delete"]),
                name="training_media_state_valid",
            ),
        ),
        migrations.CreateModel(
            name="MediaStorageOperation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("operation_type", models.CharField(choices=[("upload_cleanup", "上传补偿清理"), ("delete", "删除")], max_length=32)),
                ("state", models.CharField(choices=[("pending", "等待处理"), ("processing", "处理中")], max_length=16)),
                ("storage_key", models.CharField(max_length=1024)),
                ("attempts", models.BigIntegerField(default=0)),
                ("next_attempt_at", models.DateTimeField(blank=True, null=True)),
                ("last_error", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("media", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="storage_operations", to="training.trainingrecordmedia")),
                ("record", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="media_storage_operations", to="training.trainingrecord")),
            ],
            options={
                "indexes": [models.Index(fields=["state", "next_attempt_at", "created_at", "id"], name="training_op_due_idx")],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(operation_type__in=["upload_cleanup", "delete"]), name="training_op_type_valid"),
                    models.CheckConstraint(condition=models.Q(state__in=["pending", "processing"]), name="training_op_state_valid"),
                    models.CheckConstraint(condition=models.Q(attempts__gte=0), name="training_op_attempts_nonneg"),
                    models.CheckConstraint(condition=models.Q(models.Q(operation_type__in=["upload_cleanup", "delete"], _negated=True), models.Q(operation_type="upload_cleanup", record__isnull=False), models.Q(operation_type="delete", record__isnull=False, media__isnull=False), _connector="OR"), name="training_op_required_refs"),
                    models.UniqueConstraint(fields=("operation_type", "storage_key"), name="training_op_type_key_uniq"),
                    models.UniqueConstraint(condition=models.Q(operation_type="delete"), fields=("media",), name="training_op_delete_media_uniq"),
                ],
            },
        ),
    ]
