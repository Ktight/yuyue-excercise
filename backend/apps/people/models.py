from django.conf import settings
from django.db import models


class Coach(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "在职"
        DISABLED = "disabled", "停用"

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="coach_profile",
    )
    name = models.CharField(max_length=100)
    avatar = models.CharField(max_length=1024, blank=True, default="")
    contact = models.CharField(max_length=100, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="people_coach_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["status"], name="people_coach_status_idx"),
        ]

    def __str__(self) -> str:
        return self.name


class Member(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "正常"
        DISABLED = "disabled", "停用"

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="member_profile",
    )
    current_coach = models.ForeignKey(
        Coach,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="current_members",
    )
    name = models.CharField(max_length=100)
    avatar = models.CharField(max_length=1024, blank=True, default="")
    contact = models.CharField(max_length=100, blank=True, default="")
    training_goal = models.TextField(blank=True, default="")
    current_condition = models.TextField(blank=True, default="")
    precautions = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="people_member_status_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["current_coach", "status"],
                name="people_member_coach_status_idx",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class MemberRegistrationApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"

    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=32)
    password_hash = models.CharField(max_length=256)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reviewed_member_registration_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_member = models.OneToOneField(
        Member,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="registration_application",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "approved", "rejected"]),
                name="people_registration_status_valid",
            ),
            models.UniqueConstraint(
                fields=["mobile"],
                condition=models.Q(status="pending"),
                name="people_pending_registration_mobile_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["status", "-created_at"],
                name="people_registration_queue_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.mobile}:{self.status}"
