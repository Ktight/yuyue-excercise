from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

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
