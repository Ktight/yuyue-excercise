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


class StudentProfile(models.Model):
    class Gender(models.TextChoices):
        UNSPECIFIED = "unspecified", "未说明"
        FEMALE = "female", "女"
        MALE = "male", "男"
        OTHER = "other", "其他"

    class Status(models.TextChoices):
        ACTIVE = "active", "正常"
        DISABLED = "disabled", "停用"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="student_profiles")
    account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="student_profile",
    )
    home_store = models.ForeignKey("venues.Store", on_delete=models.PROTECT, related_name="student_profiles")
    primary_trainer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="primary_students",
    )
    gender = models.CharField(max_length=16, choices=Gender.choices, default=Gender.UNSPECIFIED)
    birth_date = models.DateField(null=True, blank=True)
    emergency_contact = models.CharField(max_length=200, blank=True, default="")
    health_notes = models.TextField(blank=True, default="")
    injury_history = models.TextField(blank=True, default="")
    contraindications = models.TextField(blank=True, default="")
    training_goal = models.CharField(max_length=500, blank=True, default="")
    preferred_style = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(gender__in=["unspecified", "female", "male", "other"]),
                name="people_student_gender_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="people_student_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "home_store", "status"], name="people_student_scope_idx"),
            models.Index(fields=["company", "primary_trainer", "status"], name="people_student_trainer_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from django.utils import timezone

        errors: dict[str, str] = {}
        if self.account_id and (
            self.account.platform_role != self.account.PlatformRole.STUDENT
            or self.account.company_id != self.company_id
        ):
            errors["account"] = "学员账号必须具有学员角色并属于同一公司。"
        if self.home_store_id and self.home_store.company_id != self.company_id:
            errors["home_store"] = "主门店必须属于学员公司。"
        if self.primary_trainer_id and (
            self.primary_trainer.platform_role != self.primary_trainer.PlatformRole.TRAINER
            or self.primary_trainer.company_id != self.company_id
        ):
            errors["primary_trainer"] = "主要训练师必须是同公司训练师。"
        if self.birth_date and self.birth_date > timezone.localdate():
            errors["birth_date"] = "出生日期不能晚于当前日期。"
        if errors:
            raise ValidationError(errors)


class MembershipEntitlement(models.Model):
    class Kind(models.TextChoices):
        COUNT = "count", "次卡"
        MONTH = "month", "月卡"
        QUARTER = "quarter", "季卡"
        YEAR = "year", "年卡"
        STORED_VALUE = "stored_value", "储值卡"

    student = models.OneToOneField(StudentProfile, on_delete=models.PROTECT, related_name="membership_entitlement")
    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="membership_entitlements")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    starts_on = models.DateField()
    expires_on = models.DateField()
    balance = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(starts_on__lte=models.F("expires_on")), name="people_entitlement_date_order"),
            models.CheckConstraint(
                condition=models.Q(kind__in=["count", "month", "quarter", "year", "stored_value"]),
                name="people_entitlement_kind_valid",
            ),
            models.CheckConstraint(condition=models.Q(balance__gte=0), name="people_entitlement_balance_nonnegative"),
            models.CheckConstraint(
                condition=(
                    models.Q(kind__in=["count", "stored_value"])
                    | models.Q(kind__in=["month", "quarter", "year"], balance=0)
                ),
                name="people_entitlement_period_balance_zero",
            ),
        ]
        indexes = [models.Index(fields=["company", "expires_on"], name="people_entitlement_exp_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        if self.student_id and self.student.company_id != self.company_id:
            raise ValidationError({"company": "会员权益必须与学员属于同一公司。"})


class MembershipEntitlementChange(models.Model):
    class Kind(models.TextChoices):
        CREATE = "create", "新建"
        RENEW = "renew", "续期"
        REPLACE = "replace", "换卡"
        BALANCE_CORRECTION = "balance_correction", "余额更正"
        ATTENDANCE_DEDUCTION = "attendance_deduction", "签到扣减"
        ATTENDANCE_CORRECTION = "attendance_correction", "签到更正"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="membership_changes")
    entitlement = models.ForeignKey(MembershipEntitlement, on_delete=models.PROTECT, related_name="changes")
    kind = models.CharField(max_length=32, choices=Kind.choices)
    before_snapshot = models.JSONField(null=True, blank=True)
    after_snapshot = models.JSONField()
    reason = models.TextField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="membership_changes")
    operated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["operated_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kind__in=[
                    "create", "renew", "replace", "balance_correction",
                    "attendance_deduction", "attendance_correction",
                ]),
                name="people_membership_change_kind_valid",
            ),
            models.CheckConstraint(condition=~models.Q(reason=""), name="people_membership_change_reason_nonempty"),
        ]
        indexes = [models.Index(fields=["company", "entitlement", "operated_at"], name="people_member_change_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        errors = {}
        if self.entitlement_id and self.entitlement.company_id != self.company_id:
            errors["company"] = "权益变更记录必须与权益属于同一公司。"
        if self.actor_id and self.actor.company_id not in (None, self.company_id):
            errors["actor"] = "权益变更操作人必须属于目标公司或为平台账号。"
        if not self.reason.strip():
            errors["reason"] = "权益变更原因不能为空。"
        if errors:
            raise ValidationError(errors)


class BodyAssessment(models.Model):
    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="body_assessments")
    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT, related_name="assessments")
    recorder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="recorded_body_assessments")
    assess_date = models.DateField()
    height = models.FloatField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True)
    posture_spine = models.CharField(max_length=100, blank=True, default="")
    posture_pelvis = models.CharField(max_length=100, blank=True, default="")
    posture_shoulder = models.CharField(max_length=100, blank=True, default="")
    flexibility_score = models.PositiveSmallIntegerField(null=True, blank=True)
    core_strength_score = models.PositiveSmallIntegerField(null=True, blank=True)
    photos = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-assess_date", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["student", "assess_date"], name="people_assessment_student_date_uniq"),
            models.CheckConstraint(condition=models.Q(height__isnull=True) | models.Q(height__gt=0), name="people_assessment_height_positive"),
            models.CheckConstraint(condition=models.Q(weight__isnull=True) | models.Q(weight__gt=0), name="people_assessment_weight_positive"),
            models.CheckConstraint(
                condition=models.Q(flexibility_score__isnull=True) | models.Q(flexibility_score__range=(1, 10)),
                name="people_assessment_flexibility_range",
            ),
            models.CheckConstraint(
                condition=models.Q(core_strength_score__isnull=True) | models.Q(core_strength_score__range=(1, 10)),
                name="people_assessment_core_range",
            ),
        ]
        indexes = [models.Index(fields=["student", "-assess_date"], name="people_assessment_date_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError
        from django.utils import timezone

        errors = {}
        if self.student_id and self.student.company_id != self.company_id:
            errors["company"] = "身体评估必须与学员属于同一公司。"
        if self.recorder_id and self.recorder.company_id not in (None, self.company_id):
            errors["recorder"] = "记录人必须属于目标公司。"
        if self.assess_date and self.assess_date > timezone.localdate():
            errors["assess_date"] = "评估日期不能晚于当前日期。"
        if len(self.photos or []) > 9:
            errors["photos"] = "身体评估最多包含 9 张照片。"
        elif not isinstance(self.photos, list) or any(
            not isinstance(photo, str) or not photo.strip() or "://" in photo
            for photo in self.photos
        ) or len(self.photos) != len(set(self.photos)):
            errors["photos"] = "身体评估照片必须是唯一的私有媒体引用。"
        if errors:
            raise ValidationError(errors)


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


class StudentRegistrationApplication(models.Model):
    """V2 tenant-scoped application; no login identity exists until approval."""

    class Status(models.TextChoices):
        PENDING = "pending", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"

    company = models.ForeignKey(
        "venues.Company", on_delete=models.PROTECT, related_name="student_registration_applications"
    )
    home_store = models.ForeignKey(
        "venues.Store", on_delete=models.PROTECT, related_name="student_registration_applications"
    )
    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=32)
    password_hash = models.CharField(max_length=256, blank=True)
    tracking_token_hash = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reviewed_student_registration_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="")
    created_student = models.OneToOneField(
        StudentProfile,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="registration_application",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["mobile"],
                condition=models.Q(status="pending"),
                name="people_v2_pending_registration_mobile_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="pending", password_hash__gt="", reviewed_by__isnull=True,
                        reviewed_at__isnull=True, rejection_reason="", created_student__isnull=True,
                    )
                    | models.Q(
                        status="approved", password_hash="", reviewed_by__isnull=False,
                        reviewed_at__isnull=False, rejection_reason="", created_student__isnull=False,
                    )
                    | (
                        models.Q(
                            status="rejected", password_hash="", reviewed_by__isnull=False,
                            reviewed_at__isnull=False, created_student__isnull=True,
                        )
                        & ~models.Q(rejection_reason="")
                    )
                ),
                name="people_v2_registration_state_consistent",
            ),
        ]
        indexes = [
            models.Index(
                fields=["company", "home_store", "status", "-created_at"],
                name="people_v2_reg_queue_idx",
            ),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        errors = {}
        if self.home_store_id and self.home_store.company_id != self.company_id:
            errors["home_store"] = "申请主门店必须属于申请公司。"
        if self.reviewed_by_id and self.reviewed_by.company_id != self.company_id:
            errors["reviewed_by"] = "审核人必须属于申请公司。"
        if self.created_student_id and (
            self.created_student.company_id != self.company_id
            or self.created_student.home_store_id != self.home_store_id
            or self.created_student.account.mobile != self.mobile
        ):
            errors["created_student"] = "审批创建的学员必须与申请公司、门店和手机号一致。"
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.company_id}:{self.mobile}:{self.status}"
