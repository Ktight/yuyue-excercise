"""User models for phone-based authentication."""

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from core.constants import (
    AccountStatus,
    StoreMembershipStatus,
    UserRole,
    VerificationPurpose,
)


class UserManager(BaseUserManager):
    """Create users authenticated by their phone number."""

    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('用户必须提供手机号')

        user = self.model(phone=str(phone).strip(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **extra_fields):
        extra_fields.setdefault('role', UserRole.SUPER_ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('超级管理员必须设置 is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('超级管理员必须设置 is_superuser=True')
        if extra_fields.get('role') != UserRole.SUPER_ADMIN:
            raise ValueError('超级管理员角色必须为 super_admin')

        return self.create_user(phone, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Project user authenticated with a unique phone number."""

    phone = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    avatar = models.URLField(null=True, blank=True)
    role = models.CharField(max_length=20, choices=UserRole.CHOICES)
    company = models.ForeignKey(
        'companies.Company',
        null=True,
        on_delete=models.SET_NULL,
        related_name='users',
    )
    store = models.ForeignKey(
        'companies.Store',
        null=True,
        on_delete=models.SET_NULL,
    )
    is_active = models.BooleanField(default=True)
    account_status = models.CharField(
        max_length=24,
        choices=AccountStatus.CHOICES,
        default=AccountStatus.ACTIVE,
        db_index=True,
    )
    consent_version = models.CharField(max_length=32, blank=True)
    consented_at = models.DateTimeField(null=True, blank=True)
    session_version = models.PositiveIntegerField(default=0)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = ['name', 'role']

    def __str__(self):
        return f'{self.name} ({self.phone})'


class VerificationChallenge(models.Model):
    """Hashed, short-lived SMS code and one-time registration token."""

    phone = models.CharField(max_length=20, db_index=True)
    purpose = models.CharField(
        max_length=32,
        choices=VerificationPurpose.CHOICES,
    )
    code_digest = models.CharField(max_length=64)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    token_digest = models.CharField(max_length=64, blank=True, db_index=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=['phone', 'purpose', '-created_at'],
                name='verify_phone_purpose_idx',
            ),
        ]


class StoreInvitation(models.Model):
    """Server-issued invitation; only a keyed digest of its secret is stored."""

    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE)
    store = models.ForeignKey('companies.Store', on_delete=models.CASCADE)
    code_digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    max_uses = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        'accounts.User',
        null=True,
        on_delete=models.SET_NULL,
        related_name='created_store_invitations',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.store_id and self.company_id != self.store.company_id:
            raise ValidationError({'store': '门店必须属于邀请对应公司。'})


class StoreApplication(models.Model):
    student = models.ForeignKey(
        'members.StudentProfile',
        on_delete=models.CASCADE,
        related_name='store_applications',
    )
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE)
    store = models.ForeignKey('companies.Store', on_delete=models.CASCADE)
    status = models.CharField(
        max_length=16,
        choices=StoreMembershipStatus.CHOICES,
        default=StoreMembershipStatus.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        'accounts.User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_store_applications',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student'],
                condition=models.Q(status=StoreMembershipStatus.PENDING),
                name='unique_pending_store_application',
            ),
        ]
        indexes = [
            models.Index(
                fields=['company', 'store', 'status'],
                name='store_application_scope_idx',
            ),
        ]


class TrainerAssignment(models.Model):
    student = models.ForeignKey(
        'members.StudentProfile',
        on_delete=models.CASCADE,
        related_name='trainer_assignments',
    )
    trainer = models.ForeignKey(
        'accounts.User',
        on_delete=models.PROTECT,
        related_name='trainer_assignment_history',
    )
    assigned_by = models.ForeignKey(
        'accounts.User',
        null=True,
        on_delete=models.SET_NULL,
        related_name='assigned_trainer_relationships',
    )
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student'],
                condition=models.Q(ended_at__isnull=True),
                name='unique_active_trainer_assignment',
            ),
        ]


class SecurityAuditEvent(models.Model):
    event_type = models.CharField(max_length=64, db_index=True)
    actor = models.ForeignKey(
        'accounts.User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='security_audit_events',
    )
    company = models.ForeignKey(
        'companies.Company',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    target_type = models.CharField(max_length=32, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    outcome = models.CharField(max_length=16)
    request_id = models.CharField(max_length=64, blank=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
