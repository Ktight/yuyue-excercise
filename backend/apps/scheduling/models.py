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
    venue = models.ForeignKey(
        "venues.Venue",
        on_delete=models.PROTECT,
        related_name="courses",
    )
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
