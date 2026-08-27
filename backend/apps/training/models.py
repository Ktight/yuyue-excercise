from django.conf import settings
from django.db import models


class TrainingPlan(models.Model):
    member = models.OneToOneField(
        "people.Member",
        on_delete=models.PROTECT,
        related_name="training_plan",
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class TrainingRecord(models.Model):
    course = models.ForeignKey(
        "scheduling.Course",
        on_delete=models.PROTECT,
        related_name="training_records",
    )
    member = models.ForeignKey(
        "people.Member",
        on_delete=models.PROTECT,
        related_name="training_records",
    )
    action_teaching = models.TextField(blank=True, default="")
    exercise_rationale = models.TextField(blank=True, default="")
    diet_guidance = models.TextField(blank=True, default="")
    completion_notes = models.TextField(blank=True, default="")
    follow_up_advice = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "member"],
                name="training_record_course_member_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(action_teaching="")
                    | ~models.Q(exercise_rationale="")
                    | ~models.Q(diet_guidance="")
                ),
                name="training_record_content_present",
            ),
        ]

    def save(self, *args, **kwargs):
        # Backwards-compatible construction for internal callers while the
        # public command always supplies the target participant explicitly.
        if self.member_id is None and self.course_id is not None:
            self.member_id = self.course.member_id
        return super().save(*args, **kwargs)


class TrainingRecordMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", "图片"
        VIDEO = "video", "视频"

    class StorageState(models.TextChoices):
        READY = "ready", "可用"
        PENDING_DELETE = "pending_delete", "等待删除"

    record = models.ForeignKey(
        TrainingRecord,
        on_delete=models.PROTECT,
        related_name="media_items",
    )
    media_type = models.CharField(max_length=16, choices=MediaType.choices)
    storage_key = models.CharField(max_length=1024)
    original_filename = models.CharField(max_length=255)
    file_size = models.BigIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_training_record_media",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sort_order = models.PositiveBigIntegerField(default=0)
    storage_state = models.CharField(
        max_length=16,
        choices=StorageState.choices,
        default=StorageState.READY,
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(media_type__in=["image", "video"]),
                name="training_media_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(file_size__gte=0),
                name="training_media_size_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(sort_order__gte=0),
                name="training_media_order_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(storage_state__in=["ready", "pending_delete"]),
                name="training_media_state_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["record", "sort_order", "uploaded_at"],
                name="training_media_order_idx",
            ),
        ]


class MediaStorageOperation(models.Model):
    class OperationType(models.TextChoices):
        UPLOAD_CLEANUP = "upload_cleanup", "上传补偿清理"
        DELETE = "delete", "删除"

    class State(models.TextChoices):
        PENDING = "pending", "等待处理"
        PROCESSING = "processing", "处理中"

    operation_type = models.CharField(max_length=32, choices=OperationType.choices)
    state = models.CharField(max_length=16, choices=State.choices)
    record = models.ForeignKey(
        TrainingRecord,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="media_storage_operations",
    )
    media = models.ForeignKey(
        TrainingRecordMedia,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="storage_operations",
    )
    storage_key = models.CharField(max_length=1024)
    attempts = models.BigIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(operation_type__in=["upload_cleanup", "delete"]),
                name="training_op_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=["pending", "processing"]),
                name="training_op_state_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(attempts__gte=0),
                name="training_op_attempts_nonneg",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(operation_type__in=["upload_cleanup", "delete"])
                    | models.Q(operation_type="upload_cleanup", record__isnull=False)
                    | models.Q(
                        operation_type="delete",
                        record__isnull=False,
                        media__isnull=False,
                    )
                ),
                name="training_op_required_refs",
            ),
            models.UniqueConstraint(
                fields=["operation_type", "storage_key"],
                name="training_op_type_key_uniq",
            ),
            models.UniqueConstraint(
                fields=["media"],
                condition=models.Q(operation_type="delete"),
                name="training_op_delete_media_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["state", "next_attempt_at", "created_at", "id"],
                name="training_op_due_idx",
            ),
        ]
