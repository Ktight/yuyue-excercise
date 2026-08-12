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
