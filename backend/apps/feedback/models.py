from django.conf import settings
from django.db import models


class StudentFeedback(models.Model):
    class Feeling(models.TextChoices):
        EASY = "easy", "轻松"
        MODERATE = "moderate", "适中"
        HARD = "hard", "吃力"

    company = models.ForeignKey(
        "venues.Company", on_delete=models.PROTECT, related_name="student_feedbacks",
    )
    class_record = models.OneToOneField(
        "training.ClassRecord", on_delete=models.PROTECT, related_name="feedback",
    )
    student = models.ForeignKey(
        "people.StudentProfile", on_delete=models.PROTECT, related_name="given_feedbacks",
    )
    feeling = models.CharField(max_length=16, choices=Feeling.choices)
    improvement_note = models.TextField(blank=True, default="")
    comment = models.TextField(blank=True, default="")
    photos = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "student_feedbacks"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(feeling__in=["easy", "moderate", "hard"]),
                name="student_feedback_feeling_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "student", "created_at"], name="feedback_student_date_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from apps.training.models import ClassRecord

        errors = {}
        if self.class_record_id:
            record = self.class_record
            if record.status != ClassRecord.Status.COMPLETED:
                errors["class_record"] = "学员只能对已完成课时档案提交反馈。"
            if record.company_id != self.company_id or record.student_id != self.student_id:
                errors["class_record"] = "反馈公司和学员必须与课时档案一致。"
        if not isinstance(self.photos, list) or len(self.photos) > 9 or any(
            not isinstance(item, str) or not item.strip() or "://" in item
            for item in self.photos
        ) or len(self.photos) != len(set(self.photos)):
            errors["photos"] = "反馈照片必须是最多 9 个不重复的私有媒体引用。"
        if errors:
            raise ValidationError(errors)


class StageReport(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        PUBLISHED = "published", "已发布"

    company = models.ForeignKey(
        "venues.Company", on_delete=models.PROTECT, related_name="stage_reports",
    )
    student = models.ForeignKey(
        "people.StudentProfile", on_delete=models.PROTECT, related_name="stage_reports",
    )
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="generated_stage_reports",
    )
    version = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    snapshot = models.JSONField(default=dict)
    trainer_comment = models.TextField(blank=True, default="")
    next_stage_advice = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "stage_reports"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "published"]),
                name="stage_report_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(version__gt=0),
                name="stage_report_version_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(start_date__lte=models.F("end_date")),
                name="stage_report_date_order",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="draft", published_at__isnull=True)
                    | models.Q(status="published", published_at__isnull=False)
                ),
                name="stage_report_publish_shape",
            ),
            models.UniqueConstraint(
                fields=["student", "version"], name="stage_report_student_version_uniq",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "student", "status", "end_date"], name="report_student_status_idx"),
            models.Index(fields=["company", "generated_by", "status"], name="report_trainer_status_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from django.utils import timezone
        from apps.accounts.models import UserAccount

        errors = {}
        if self.student_id and self.student.company_id != self.company_id:
            errors["student"] = "报告学员必须属于同一公司。"
        if self.generated_by_id and (
            self.generated_by.company_id != self.company_id
            or self.generated_by.platform_role != UserAccount.PlatformRole.TRAINER
        ):
            errors["generated_by"] = "报告生成人必须是同公司训练师。"
        if self.start_date and self.end_date and self.start_date > self.end_date:
            errors["end_date"] = "报告结束日期不能早于开始日期。"
        if self.end_date and self.end_date > timezone.localdate():
            errors["end_date"] = "报告结束日期不能晚于今天。"
        required_snapshot = {
            "schema_version", "generated_at", "period", "total_sessions", "attendance",
            "rating_trend", "assessment_comparison", "feedback_distribution",
            "trainer_comment_summary", "student_feedback_summary",
        }
        if not isinstance(self.snapshot, dict) or set(self.snapshot) != required_snapshot:
            errors["snapshot"] = "报告快照结构无效。"
        if errors:
            raise ValidationError(errors)
