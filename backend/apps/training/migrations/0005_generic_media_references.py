import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("training", "0004_training_record_per_member"),
        ("venues", "0004_frozen_organization_contract"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="MediaReference",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("purpose", models.CharField(choices=[("avatar", "账号头像"), ("course_template_cover", "课程模板封面"), ("body_assessment", "身体评估"), ("student_feedback", "学员反馈")], max_length=32)),
                ("object_id", models.PositiveBigIntegerField(blank=True, null=True)),
                ("storage_key", models.CharField(max_length=1024, unique=True)),
                ("thumbnail_storage_key", models.CharField(max_length=1024, unique=True)),
                ("original_filename", models.CharField(max_length=255)),
                ("content_type", models.CharField(max_length=64)),
                ("file_size", models.PositiveBigIntegerField()),
                ("thumbnail_content_type", models.CharField(default="image/jpeg", max_length=64)),
                ("thumbnail_file_size", models.PositiveBigIntegerField()),
                ("state", models.CharField(choices=[("uploading", "上传中"), ("available", "可用"), ("pending_delete", "等待删除"), ("upload_failed", "上传失败")], default="uploading", max_length=20)),
                ("sort_order", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="media_references", to="venues.company")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="uploaded_media_references", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddField(
            model_name="mediastorageoperation",
            name="media_reference",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="storage_operations", to="training.mediareference"),
        ),
        migrations.RemoveConstraint(model_name="mediastorageoperation", name="training_op_required_refs"),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("purpose__in", ["avatar", "course_template_cover", "body_assessment", "student_feedback"])), name="media_ref_purpose_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("content_type__in", ["image/jpeg", "image/png", "image/webp"])), name="media_ref_image_type_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("thumbnail_content_type", "image/jpeg")), name="media_ref_thumb_type_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("file_size__gt", 0), ("file_size__lte", 10485760)), name="media_ref_size_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("thumbnail_file_size__gt", 0), ("thumbnail_file_size__lte", 2097152)), name="media_ref_thumb_size_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("state__in", ["uploading", "available", "pending_delete", "upload_failed"])), name="media_ref_state_valid"),
        ),
        migrations.AddConstraint(
            model_name="mediareference",
            constraint=models.CheckConstraint(condition=models.Q(("purpose", "avatar"), ("company__isnull", False), _connector="OR"), name="media_ref_company_required"),
        ),
        migrations.AddConstraint(
            model_name="mediastorageoperation",
            constraint=models.CheckConstraint(
                condition=(
                    ~models.Q(operation_type__in=["upload_cleanup", "delete"])
                    | models.Q(operation_type="upload_cleanup", record__isnull=False)
                    | models.Q(operation_type="upload_cleanup", media_reference__isnull=False)
                    | models.Q(operation_type="delete", record__isnull=False, media__isnull=False)
                    | models.Q(operation_type="delete", media_reference__isnull=False)
                ),
                name="training_op_required_refs",
            ),
        ),
        migrations.AddIndex(model_name="mediareference", index=models.Index(fields=["company", "purpose", "object_id", "sort_order"], name="media_ref_object_idx")),
        migrations.AddIndex(model_name="mediareference", index=models.Index(fields=["state", "created_at"], name="media_ref_state_idx")),
    ]
