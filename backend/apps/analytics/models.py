import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


ALERT_KEY_PATTERN = re.compile(
    r"^[a-z0-9_-]+:[a-z0-9_-]+:[a-z0-9_-]+:[a-z0-9_-]+$"
)


class AlertReceipt(models.Model):
    """The user's disposition of one currently or historically derived alert."""

    class Status(models.TextChoices):
        READ = "read", "已读"
        IGNORED = "ignored", "已忽略"

    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="alert_receipts",
    )
    alert_key = models.CharField(max_length=255)
    status = models.CharField(max_length=16, choices=Status.choices)
    disposed_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "alert_receipts"
        ordering = ["-disposed_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["account", "alert_key"],
                name="analytics_receipt_account_key_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["read", "ignored"]),
                name="analytics_receipt_status_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["account", "status", "disposed_at"],
                name="analytics_receipt_user_idx",
            ),
        ]

    def clean(self) -> None:
        if not ALERT_KEY_PATTERN.fullmatch(self.alert_key or ""):
            raise ValidationError({"alert_key": "提醒键格式无效。"})

    def __str__(self) -> str:
        return f"{self.account_id}:{self.alert_key}:{self.status}"
