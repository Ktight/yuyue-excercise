from django.conf import settings
from django.db import models


class Course(models.Model):
    class ScheduleStatus(models.TextChoices):
        SCHEDULED = "scheduled", "正常"
        CANCELLED = "cancelled", "已取消"

    coach = models.ForeignKey(
        "people.Coach",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    member = models.ForeignKey(
        "people.Member",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    participants = models.ManyToManyField(
        "people.Member",
        through="CourseParticipant",
        related_name="participating_courses",
    )
    venue = models.ForeignKey(
        "venues.Venue",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    title = models.CharField(max_length=120, default="私教课程")
    description = models.TextField(blank=True, default="")
    practice_reminder = models.TextField(blank=True, default="")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    schedule_status = models.CharField(
        max_length=16,
        choices=ScheduleStatus.choices,
        default=ScheduleStatus.SCHEDULED,
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_courses",
    )
    cancellation_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(starts_at__lt=models.F("ends_at")),
                name="scheduling_course_time_order",
            ),
            models.CheckConstraint(
                condition=models.Q(schedule_status__in=["scheduled", "cancelled"]),
                name="scheduling_course_status_valid",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(schedule_status__in=["scheduled", "cancelled"])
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
        ]
        indexes = [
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
        ]


class CourseParticipant(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="participant_links",
    )
    member = models.ForeignKey(
        "people.Member",
        on_delete=models.PROTECT,
        related_name="course_participations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "member"],
                name="scheduling_course_participant_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["member", "course"],
                name="sched_part_member_course_idx",
            ),
        ]


class CourseMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", "图片"
        VIDEO = "video", "视频"

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="media_items",
    )
    media_type = models.CharField(max_length=16, choices=MediaType.choices)
    storage_key = models.CharField(max_length=255, unique=True)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_course_media",
    )
    sort_order = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(media_type__in=["image", "video"]),
                name="scheduling_media_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(file_size__gte=0),
                name="scheduling_media_size_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(sort_order__gte=0),
                name="scheduling_media_order_nonnegative",
            ),
        ]
        indexes = [
            models.Index(
                fields=["course", "sort_order", "created_at", "id"],
                name="sched_media_course_order_idx",
            ),
        ]
