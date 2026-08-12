from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import UserAccountManager


class UserAccount(AbstractBaseUser, PermissionsMixin):
    class Status(models.TextChoices):
        ACTIVE = "active", "正常"
        DISABLED = "disabled", "停用"

    mobile = models.CharField(max_length=32, unique=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    roles = models.ManyToManyField(
        "Role",
        through="AccountRole",
        related_name="accounts",
        blank=True,
    )

    objects = UserAccountManager()

    USERNAME_FIELD = "mobile"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="accounts_user_status_valid",
            ),
        ]

    @property
    def is_active(self) -> bool:
        return self.status == self.Status.ACTIVE

    def __str__(self) -> str:
        return self.mobile


class Role(models.Model):
    class Code(models.TextChoices):
        OWNER = "owner", "老板"
        COACH = "coach", "教练"
        MEMBER = "member", "会员"

    code = models.CharField(max_length=16, choices=Code.choices, unique=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(code__in=["owner", "coach", "member"]),
                name="accounts_role_code_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.code


class AccountRole(models.Model):
    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="account_roles",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name="account_roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["account", "role"],
                name="accounts_account_role_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.account_id}:{self.role_id}"
