from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import UserAccountManager


class UserAccount(AbstractBaseUser, PermissionsMixin):
    class PlatformRole(models.TextChoices):
        SUPER_ADMIN = "super_admin", "超级管理员"
        COMPANY_ADMIN = "company_admin", "公司管理员"
        STORE_MANAGER = "store_manager", "门店经理"
        TRAINER = "trainer", "训练师"
        STUDENT = "student", "学员"

    class Status(models.TextChoices):
        ACTIVE = "active", "正常"
        DISABLED = "disabled", "停用"

    mobile = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=100, blank=True, default="")
    avatar = models.CharField(max_length=1024, blank=True, default="")
    platform_role = models.CharField(
        max_length=24,
        choices=PlatformRole.choices,
        null=True,
        blank=True,
        default=None,
    )
    company = models.ForeignKey(
        "venues.Company",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="accounts",
    )
    primary_store = models.ForeignKey(
        "venues.Store",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="primary_accounts",
    )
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
            models.CheckConstraint(
                condition=(
                    models.Q(platform_role__isnull=True)
                    | models.Q(platform_role__in=[
                        "super_admin", "company_admin", "store_manager", "trainer", "student",
                    ])
                ),
                name="accounts_platform_role_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(platform_role__isnull=True, company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role="super_admin", company__isnull=True, primary_store__isnull=True)
                    | models.Q(platform_role="company_admin", company__isnull=False, primary_store__isnull=True)
                    | models.Q(platform_role="trainer", company__isnull=False)
                    | models.Q(platform_role="store_manager", company__isnull=False, primary_store__isnull=False)
                    | models.Q(platform_role="student", company__isnull=False, primary_store__isnull=False)
                ),
                name="accounts_role_tenant_scope_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "platform_role", "status"], name="accounts_tenant_role_idx"),
        ]

    def clean(self) -> None:
        super().clean()
        if self.primary_store_id and self.company_id and self.primary_store.company_id != self.company_id:
            from django.core.exceptions import ValidationError

            raise ValidationError({"primary_store": "主门店必须属于账号公司。"})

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
