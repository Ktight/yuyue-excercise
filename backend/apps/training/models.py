from django.conf import settings
from django.db import models
import uuid


class TrainingPlan(models.Model):
    class ModelVersion(models.TextChoices):
        LEGACY = "legacy", "V1 规划"
        V2 = "v2", "V2 规划"

    class Status(models.TextChoices):
        ACTIVE = "active", "进行中"
        PAUSED = "paused", "已暂停"
        COMPLETED = "completed", "已完成"

    member = models.OneToOneField(
        "people.Member",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="training_plan",
    )
    content = models.TextField(blank=True, default="")
    model_version = models.CharField(
        max_length=16, choices=ModelVersion.choices, default=ModelVersion.LEGACY
    )
    company = models.ForeignKey(
        "venues.Company", null=True, blank=True, on_delete=models.PROTECT,
        related_name="training_plans",
    )
    student = models.ForeignKey(
        "people.StudentProfile", null=True, blank=True, on_delete=models.PROTECT,
        related_name="training_plans",
    )
    trainer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="created_training_plans",
    )
    title = models.CharField(max_length=200, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    target_frequency_per_week = models.PositiveIntegerField(default=2)
    goal_description = models.TextField(blank=True, default="")
    focus_tags = models.JSONField(default=list, blank=True)
    next_session_number = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "training_plans"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(model_version__in=["legacy", "v2"]),
                name="training_plan_version_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "paused", "completed"]),
                name="training_plan_status_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        model_version="legacy", member__isnull=False,
                        company__isnull=True, student__isnull=True, trainer__isnull=True,
                        start_date__isnull=True, end_date__isnull=True,
                    )
                    | models.Q(
                        model_version="v2", member__isnull=True,
                        company__isnull=False, student__isnull=False, trainer__isnull=False,
                        start_date__isnull=False, end_date__isnull=False,
                        target_frequency_per_week__gt=0, next_session_number__gt=0,
                    )
                ),
                name="training_plan_version_shape",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(model_version="legacy")
                    | models.Q(start_date__lte=models.F("end_date"))
                ),
                name="training_plan_date_order",
            ),
            models.UniqueConstraint(
                fields=["student"],
                condition=models.Q(model_version="v2", status="active"),
                name="training_plan_one_active_student",
            ),
        ]
        indexes = [
            models.Index(
                fields=["company", "student", "status", "start_date"],
                name="training_plan_student_idx",
            ),
            models.Index(
                fields=["company", "trainer", "status"],
                name="training_plan_trainer_idx",
            ),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from apps.accounts.models import UserAccount

        errors = {}
        if self.model_version == self.ModelVersion.LEGACY:
            if self.member_id is None:
                errors["member"] = "V1 规划必须关联会员。"
            if not self.content.strip():
                errors["content"] = "规划内容不能为空。"
        elif self.model_version == self.ModelVersion.V2:
            if not self.title.strip():
                errors["title"] = "规划标题不能为空。"
            if not self.goal_description.strip():
                errors["goal_description"] = "目标说明不能为空。"
            if self.start_date and self.end_date and self.start_date > self.end_date:
                errors["end_date"] = "结束日期不能早于开始日期。"
            if self.company_id and self.student_id and self.student.company_id != self.company_id:
                errors["student"] = "规划学员必须属于同一公司。"
            if self.company_id and self.trainer_id and (
                self.trainer.company_id != self.company_id
                or self.trainer.platform_role != UserAccount.PlatformRole.TRAINER
            ):
                errors["trainer"] = "规划训练师必须是同公司训练师。"
            if self.student_id and self.trainer_id and self.student.primary_trainer_id != self.trainer_id:
                errors["trainer"] = "规划训练师必须是学员当前主要训练师。"
            if not isinstance(self.focus_tags, list) or any(
                not isinstance(item, str) or not item.strip() for item in self.focus_tags
            ) or len(self.focus_tags) != len(set(item.strip() for item in self.focus_tags if isinstance(item, str))):
                errors["focus_tags"] = "训练重点标签必须是无空值、无重复的字符串数组。"
        else:
            errors["model_version"] = "规划版本无效。"
        if errors:
            raise ValidationError(errors)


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


class ClassRecord(models.Model):
    """V2 one-student/one-attendance teaching record."""

    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        COMPLETED = "completed", "已完成"

    company = models.ForeignKey(
        "venues.Company", on_delete=models.PROTECT, related_name="class_records"
    )
    attendance = models.OneToOneField(
        "scheduling.Attendance", on_delete=models.PROTECT, related_name="class_record"
    )
    schedule = models.ForeignKey(
        "scheduling.CourseSchedule", on_delete=models.PROTECT, related_name="class_records"
    )
    student = models.ForeignKey(
        "people.StudentProfile", on_delete=models.PROTECT, related_name="class_records"
    )
    trainer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="taught_class_records"
    )
    store = models.ForeignKey(
        "venues.Store", on_delete=models.PROTECT, related_name="class_records"
    )
    plan = models.ForeignKey(
        TrainingPlan, null=True, blank=True, on_delete=models.PROTECT, related_name="class_records"
    )
    source_template = models.ForeignKey(
        "ClassTemplate", null=True, blank=True, on_delete=models.PROTECT,
        related_name="derived_records",
    )
    class_date = models.DateField()
    theme = models.CharField(max_length=200)
    session_number = models.PositiveIntegerField(null=True, blank=True)
    pose_sequence = models.JSONField(default=dict, blank=True)
    trainer_notes = models.TextField(blank=True, default="")
    homework = models.TextField(blank=True, default="")
    completion_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    improvement_tags = models.JSONField(default=list, blank=True)
    next_focus = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "class_records"
        ordering = ["-class_date", "-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "completed"]),
                name="class_record_status_valid",
            ),
            models.CheckConstraint(
                condition=(models.Q(completion_rating__isnull=True) | models.Q(completion_rating__range=(1, 5))),
                name="class_record_rating_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(plan__isnull=True, session_number__isnull=True)
                    | models.Q(plan__isnull=False, session_number__gt=0)
                ),
                name="class_record_plan_session_shape",
            ),
            models.UniqueConstraint(
                fields=["plan", "session_number"],
                condition=models.Q(plan__isnull=False),
                name="class_record_plan_session_uniq",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "student", "status", "class_date"], name="class_record_student_idx"),
            models.Index(fields=["company", "trainer", "status", "class_date"], name="class_record_trainer_idx"),
            models.Index(fields=["schedule", "status"], name="class_record_schedule_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from apps.scheduling.models import Attendance

        errors = {}
        if self.attendance_id:
            attendance = self.attendance
            if attendance.status not in [Attendance.Status.PRESENT, Attendance.Status.LATE]:
                errors["attendance"] = "只有出勤或迟到签到可以创建课时档案。"
            if (
                attendance.company_id != self.company_id
                or attendance.schedule_id != self.schedule_id
                or attendance.student_id != self.student_id
            ):
                errors["attendance"] = "档案的公司、场次和学员必须与签到一致。"
        if self.schedule_id:
            schedule = self.schedule
            if self.trainer_id != schedule.trainer_id or self.store_id != schedule.store_id:
                errors["schedule"] = "档案训练师和门店必须来自授课场次。"
            if self.class_date != schedule.starts_at.astimezone().date():
                errors["class_date"] = "上课日期必须从场次开始时间派生。"
        if self.source_template_id and self.source_template.company_id != self.company_id:
            errors["source_template"] = "来源模板必须属于同一公司。"
        if self.plan_id and (
            self.plan.model_version != TrainingPlan.ModelVersion.V2
            or self.plan.company_id != self.company_id
            or self.plan.student_id != self.student_id
            or not self.plan.start_date <= self.class_date <= self.plan.end_date
        ):
            errors["plan"] = "训练规划必须属于同一公司和学员，并覆盖上课日期。"
        if not self.theme.strip():
            errors["theme"] = "课时主题不能为空。"
        if errors:
            raise ValidationError(errors)


class ClassMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", "图片"
        VIDEO = "video", "视频"

    class StorageState(models.TextChoices):
        UPLOADING = "uploading", "上传中"
        AVAILABLE = "available", "可用"
        PENDING_DELETE = "pending_delete", "等待删除"
        UPLOAD_FAILED = "upload_failed", "上传失败"

    class_record = models.ForeignKey(ClassRecord, on_delete=models.PROTECT, related_name="media")
    media_type = models.CharField(max_length=16, choices=MediaType.choices)
    storage_key = models.CharField(max_length=1024, unique=True)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=64, default="image/jpeg")
    file_size = models.PositiveBigIntegerField()
    thumbnail_storage_key = models.CharField(max_length=1024, null=True, blank=True, unique=True)
    caption = models.CharField(max_length=500, blank=True, default="")
    annotations = models.JSONField(null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploaded_class_media"
    )
    storage_state = models.CharField(
        max_length=20, choices=StorageState.choices, default=StorageState.UPLOADING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "class_media"
        ordering = ["sort_order", "created_at", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(media_type__in=["image", "video"]), name="class_media_type_valid"),
            models.CheckConstraint(
                condition=models.Q(content_type__in=["image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime"]),
                name="class_media_content_type_valid",
            ),
            models.CheckConstraint(condition=models.Q(file_size__gt=0, file_size__lte=10 * 1024 * 1024), name="class_media_size_valid"),
            models.CheckConstraint(
                condition=models.Q(storage_state__in=["uploading", "available", "pending_delete", "upload_failed"]),
                name="class_media_state_valid",
            ),
            models.CheckConstraint(
                condition=(models.Q(media_type="image") | models.Q(annotations__isnull=True)),
                name="class_media_video_annotations_empty",
            ),
        ]
        indexes = [models.Index(fields=["class_record", "sort_order", "id"], name="class_media_order_idx")]


class ClassTemplate(models.Model):
    class Scope(models.TextChoices):
        PERSONAL = "personal", "个人"
        COMPANY_SHARED = "company_shared", "公司共享"

    class Status(models.TextChoices):
        ACTIVE = "active", "启用"
        DISABLED = "disabled", "停用"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="class_templates")
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="class_templates")
    name = models.CharField(max_length=120)
    scope = models.CharField(max_length=20, choices=Scope.choices)
    course_template = models.ForeignKey(
        "scheduling.CourseTemplate", null=True, blank=True, on_delete=models.PROTECT,
        related_name="class_templates",
    )
    pose_sequence = models.JSONField(default=dict)
    notes_template = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "class_templates"
        ordering = ["scope", "name", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(scope__in=["personal", "company_shared"]), name="class_template_scope_valid"),
            models.CheckConstraint(condition=models.Q(status__in=["active", "disabled"]), name="class_template_status_valid"),
            models.UniqueConstraint(
                fields=["company", "creator", "name"], condition=models.Q(scope="personal"),
                name="class_template_personal_name_uniq",
            ),
            models.UniqueConstraint(
                fields=["company", "name"], condition=models.Q(scope="company_shared"),
                name="class_template_shared_name_uniq",
            ),
        ]
        indexes = [models.Index(fields=["company", "scope", "status"], name="class_template_scope_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from apps.accounts.models import UserAccount

        errors = {}
        if self.creator_id and self.creator.company_id not in (None, self.company_id):
            errors["creator"] = "模板创建人必须属于目标公司。"
        if self.scope == self.Scope.PERSONAL and self.creator_id and self.creator.platform_role != UserAccount.PlatformRole.TRAINER:
            errors["creator"] = "个人模板只能由同公司训练师创建。"
        if self.scope == self.Scope.COMPANY_SHARED and self.creator_id and self.creator.platform_role not in [
            UserAccount.PlatformRole.SUPER_ADMIN, UserAccount.PlatformRole.COMPANY_ADMIN,
        ]:
            errors["creator"] = "公司共享模板只能由公司管理员维护。"
        if self.course_template_id and self.course_template.company_id != self.company_id:
            errors["course_template"] = "关联课程模板必须属于同一公司。"
        if not self.name.strip():
            errors["name"] = "模板名称不能为空。"
        if errors:
            raise ValidationError(errors)


class MediaReference(models.Model):
    class Purpose(models.TextChoices):
        AVATAR = "avatar", "账号头像"
        COURSE_TEMPLATE_COVER = "course_template_cover", "课程模板封面"
        BODY_ASSESSMENT = "body_assessment", "身体评估"
        STUDENT_FEEDBACK = "student_feedback", "学员反馈"

    class State(models.TextChoices):
        UPLOADING = "uploading", "上传中"
        AVAILABLE = "available", "可用"
        PENDING_DELETE = "pending_delete", "等待删除"
        UPLOAD_FAILED = "upload_failed", "上传失败"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        "venues.Company", null=True, blank=True, on_delete=models.PROTECT,
        related_name="media_references",
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="uploaded_media_references",
    )
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    storage_key = models.CharField(max_length=1024, unique=True)
    thumbnail_storage_key = models.CharField(max_length=1024, unique=True)
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=64)
    file_size = models.PositiveBigIntegerField()
    thumbnail_content_type = models.CharField(max_length=64, default="image/jpeg")
    thumbnail_file_size = models.PositiveBigIntegerField()
    state = models.CharField(max_length=20, choices=State.choices, default=State.UPLOADING)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def reference(self) -> str:
        return f"media:{self.id.hex}"

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(purpose__in=["avatar", "course_template_cover", "body_assessment", "student_feedback"]),
                name="media_ref_purpose_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(content_type__in=["image/jpeg", "image/png", "image/webp"]),
                name="media_ref_image_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(thumbnail_content_type="image/jpeg"),
                name="media_ref_thumb_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(file_size__gt=0, file_size__lte=10 * 1024 * 1024),
                name="media_ref_size_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(thumbnail_file_size__gt=0, thumbnail_file_size__lte=2 * 1024 * 1024),
                name="media_ref_thumb_size_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=["uploading", "available", "pending_delete", "upload_failed"]),
                name="media_ref_state_valid",
            ),
            models.CheckConstraint(
                condition=(models.Q(purpose="avatar") | models.Q(company__isnull=False)),
                name="media_ref_company_required",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "purpose", "object_id", "sort_order"], name="media_ref_object_idx"),
            models.Index(fields=["state", "created_at"], name="media_ref_state_idx"),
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
    company = models.ForeignKey(
        "venues.Company", null=True, blank=True, on_delete=models.PROTECT,
        related_name="media_storage_operations",
    )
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
    media_reference = models.ForeignKey(
        MediaReference,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="storage_operations",
    )
    class_record = models.ForeignKey(
        ClassRecord, null=True, blank=True, on_delete=models.PROTECT,
        related_name="media_storage_operations",
    )
    class_media = models.ForeignKey(
        ClassMedia, null=True, blank=True, on_delete=models.PROTECT,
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
                    | models.Q(operation_type="upload_cleanup", media_reference__isnull=False)
                    | models.Q(operation_type="upload_cleanup", class_record__isnull=False)
                    | models.Q(
                        operation_type="delete",
                        record__isnull=False,
                        media__isnull=False,
                    )
                    | models.Q(operation_type="delete", media_reference__isnull=False)
                    | models.Q(
                        operation_type="delete",
                        class_record__isnull=False,
                        class_media__isnull=False,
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
