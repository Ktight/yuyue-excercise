from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.accounts.models import User
from apps.companies.models import Company, Store
from core.constants import Gender, MemberCardType, ProfileClaimStatus
from core.mixins import TenantModelMixin


class StudentProfile(TenantModelMixin):
    company = models.ForeignKey(
        Company,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    user = models.OneToOneField(
        User,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    phone_normalized = models.CharField(max_length=20, db_index=True, default='')
    display_name = models.CharField(max_length=100, default='')
    claim_status = models.CharField(
        max_length=12,
        choices=ProfileClaimStatus.CHOICES,
        default=ProfileClaimStatus.CLAIMED,
        db_index=True,
    )
    home_store = models.ForeignKey(
        Store,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='students',
    )
    primary_trainer = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
        related_name='assigned_students',
    )
    gender = models.CharField(max_length=10, choices=Gender.CHOICES, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    member_card_type = models.CharField(
        max_length=10,
        choices=MemberCardType.CHOICES,
        default=MemberCardType.COUNT,
    )
    member_card_start = models.DateField(null=True, blank=True)
    member_card_expire = models.DateField(null=True, blank=True, db_index=True)
    member_card_balance = models.IntegerField(default=0)
    member_card_active = models.BooleanField(default=True)
    health_notes = models.TextField(blank=True)
    injury_history = models.TextField(blank=True)
    contraindications = models.TextField(blank=True)
    training_goal = models.CharField(max_length=255, blank=True)
    preferred_style = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = 'student_profiles'
        indexes = [
            models.Index(
                fields=['company', 'member_card_expire'],
                name='student_company_expire_idx',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['id', 'company'],
                name='unique_studentprofile_id_company',
            ),
            models.CheckConstraint(
                condition=Q(member_card_balance__gte=0),
                name='student_member_balance_nonnegative',
            ),
            models.CheckConstraint(
                condition=(
                    Q(member_card_start__isnull=True)
                    | Q(member_card_expire__isnull=True)
                    | Q(member_card_expire__gte=F('member_card_start'))
                ),
                name='student_member_date_order',
            ),
        ]

    def __str__(self):
        name = self.user.name if self.user_id else self.display_name
        store = self.home_store.name if self.home_store_id else '待选择门店'
        return f'{name} - {store}'

    def save(self, *args, **kwargs):
        if self.user_id:
            self.phone_normalized = self.user.phone
            if not self.display_name:
                self.display_name = self.user.name
            self.claim_status = ProfileClaimStatus.CLAIMED
            if kwargs.get('update_fields') is not None:
                kwargs['update_fields'] = set(kwargs['update_fields']) | {
                    'phone_normalized', 'display_name', 'claim_status'
                }
        super().save(*args, **kwargs)


class BodyAssessment(models.Model):
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='assessments',
    )
    assess_date = models.DateField()
    height = models.FloatField(null=True)
    weight = models.FloatField(null=True)
    posture_spine = models.CharField(max_length=100, blank=True)
    posture_pelvis = models.CharField(max_length=100, blank=True)
    posture_shoulder = models.CharField(max_length=100, blank=True)
    flexibility_score = models.IntegerField(
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    core_strength_score = models.IntegerField(
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    photos = models.JSONField(default=list)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'body_assessments'
        ordering = ['-assess_date']
        constraints = [
            models.CheckConstraint(
                condition=Q(height__isnull=True) | Q(height__gt=0),
                name='assessment_height_positive',
            ),
            models.CheckConstraint(
                condition=Q(weight__isnull=True) | Q(weight__gt=0),
                name='assessment_weight_positive',
            ),
            models.CheckConstraint(
                condition=(
                    Q(flexibility_score__isnull=True)
                    | Q(flexibility_score__range=(1, 10))
                ),
                name='assessment_flexibility_range',
            ),
            models.CheckConstraint(
                condition=(
                    Q(core_strength_score__isnull=True)
                    | Q(core_strength_score__range=(1, 10))
                ),
                name='assessment_core_strength_range',
            ),
        ]


class MembershipTransaction(TenantModelMixin):
    """Immutable audit ledger for every membership balance mutation."""

    KIND_CHOICES = (
        ('booking_debit', '预约扣次'),
        ('booking_refund', '取消返还'),
        ('manual_adjustment', '人工调整'),
    )
    profile = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name='membership_transactions',
    )
    kind = models.CharField(max_length=32, choices=KIND_CHOICES)
    delta = models.IntegerField()
    balance_before = models.PositiveIntegerField()
    balance_after = models.PositiveIntegerField()
    idempotency_key = models.CharField(max_length=128, unique=True)
    source_type = models.CharField(max_length=32, blank=True)
    source_id = models.CharField(max_length=64, blank=True)
    actor = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='membership_transactions_created',
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'membership_transactions'
        ordering = ['created_at', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['id', 'company'],
                name='unique_membership_tx_id_company',
            ),
            models.CheckConstraint(
                condition=Q(balance_after=F('balance_before') + F('delta')),
                name='membership_transaction_balances_match_delta',
            ),
        ]
