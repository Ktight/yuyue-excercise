from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from core.mixins import TenantModelMixin


class TrainingPlan(TenantModelMixin):
    """A student's trainer-authored plan for a bounded training period."""

    STATUS_CHOICES = (
        ('active', '进行中'),
        ('completed', '已完成'),
        ('paused', '已暂停'),
    )

    student = models.ForeignKey(
        'members.StudentProfile',
        on_delete=models.CASCADE,
        related_name='training_plans',
    )
    trainer = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='created_plans',
    )
    title = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    target_frequency_per_week = models.PositiveIntegerField(default=2)
    goal_description = models.TextField()
    focus_tags = models.JSONField(default=list)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
    )

    class Meta:
        db_table = 'training_plans'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['company', 'status'],
                name='plan_company_status_idx',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['id', 'company'],
                name='unique_trainingplan_id_company',
            ),
            models.UniqueConstraint(
                fields=['student'],
                condition=Q(status='active'),
                name='unique_active_training_plan_per_student',
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=F('start_date')),
                name='training_plan_date_order',
            ),
            models.CheckConstraint(
                condition=Q(target_frequency_per_week__gt=0),
                name='training_frequency_positive',
            ),
        ]

    def __str__(self):
        return self.title


class ClassRecord(TenantModelMixin):
    STATUS_CHOICES = (
        ('draft', '草稿'),
        ('completed', '完成'),
    )

    attendance = models.OneToOneField(
        'attendance.Attendance',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='class_record',
    )
    schedule = models.ForeignKey(
        'courses.CourseSchedule',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='class_records',
    )
    student = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='class_records',
    )
    trainer = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='taught_records',
    )
    store = models.ForeignKey(
        'companies.Store',
        on_delete=models.CASCADE,
        related_name='class_records',
    )
    plan = models.ForeignKey(
        'TrainingPlan',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='class_records',
    )
    class_date = models.DateField()
    theme = models.CharField(max_length=200)
    session_number = models.PositiveIntegerField(default=1)
    pose_sequence = models.JSONField(default=dict)
    trainer_notes = models.TextField(blank=True)
    homework = models.TextField(blank=True)
    completion_rating = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    improvement_tags = models.JSONField(default=list)
    next_focus = models.CharField(max_length=200, blank=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='draft',
    )

    class Meta:
        db_table = 'class_records'
        ordering = ['-class_date', '-created_at']
        indexes = [
            models.Index(
                fields=['company', 'class_date'],
                name='record_company_date_idx',
            ),
            models.Index(
                fields=['company', 'status'],
                name='record_company_status_idx',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['id', 'company'],
                name='unique_classrecord_id_company',
            ),
            models.CheckConstraint(
                condition=Q(session_number__gt=0),
                name='class_record_session_positive',
            ),
            models.CheckConstraint(
                condition=(
                    Q(completion_rating__isnull=True)
                    | Q(completion_rating__range=(1, 5))
                ),
                name='class_record_rating_range',
            ),
        ]

    def __str__(self):
        return f'{self.student.name} - {self.class_date} - {self.theme}'


class UploadedMediaAsset(TenantModelMixin):
    """Tenant-owned upload that may be attached to one class record."""

    MEDIA_TYPE_CHOICES = (
        ('image', '图片'),
        ('video', '视频'),
    )

    uploader = models.ForeignKey(
        'accounts.User',
        on_delete=models.PROTECT,
        related_name='uploaded_training_assets',
    )
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    storage_name = models.CharField(max_length=500, unique=True)
    file_url = models.URLField(max_length=1000, unique=True)
    thumbnail_url = models.URLField(max_length=1000, blank=True)

    class Meta:
        db_table = 'uploaded_media_assets'
        ordering = ['-created_at']


class ClassMedia(models.Model):
    MEDIA_TYPE_CHOICES = (
        ('image', '图片'),
        ('video', '视频'),
    )

    class_record = models.ForeignKey(
        ClassRecord,
        on_delete=models.CASCADE,
        related_name='media',
    )
    upload_asset = models.OneToOneField(
        UploadedMediaAsset,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='attachment',
    )
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    file_url = models.URLField()
    thumbnail_url = models.URLField(blank=True)
    caption = models.CharField(max_length=255, blank=True)
    annotations = models.JSONField(null=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'class_media'

    def __str__(self):
        return f'{self.class_record} - {self.get_media_type_display()}'


class ClassTemplate(TenantModelMixin):
    SCOPE_CHOICES = (
        ('personal', '个人'),
        ('company_shared', '公司共享'),
    )

    trainer = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='class_templates',
    )
    name = models.CharField(max_length=200)
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES)
    course_template = models.ForeignKey(
        'courses.CourseTemplate',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='class_templates',
    )
    pose_sequence = models.JSONField()
    notes_template = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'class_templates'

    def __str__(self):
        return self.name
