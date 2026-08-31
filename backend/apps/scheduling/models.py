from django.conf import settings
from django.db import models


class CourseTemplate(models.Model):
    class Category(models.TextChoices):
        PRIVATE = "private", "私教"
        SMALL_GROUP = "small_group", "小班课"
        GROUP = "group", "团课"

    class Difficulty(models.TextChoices):
        BEGINNER = "beginner", "初级"
        INTERMEDIATE = "intermediate", "中级"
        ADVANCED = "advanced", "高级"

    class Status(models.TextChoices):
        ACTIVE = "active", "启用"
        DISABLED = "disabled", "停用"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="course_templates")
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices)
    default_duration_minutes = models.PositiveIntegerField()
    default_capacity = models.PositiveIntegerField()
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices)
    description = models.TextField(blank=True, default="")
    cover = models.CharField(max_length=1024, blank=True, default="")
    count_cost = models.PositiveIntegerField(default=1)
    stored_value_cost = models.PositiveBigIntegerField(default=1)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "name"], name="scheduling_template_company_name_uniq"),
            models.CheckConstraint(condition=models.Q(default_duration_minutes__gt=0), name="scheduling_template_duration_positive"),
            models.CheckConstraint(condition=models.Q(default_capacity__gt=0), name="scheduling_template_capacity_positive"),
            models.CheckConstraint(condition=models.Q(count_cost__gt=0), name="scheduling_template_count_cost_positive"),
            models.CheckConstraint(condition=models.Q(stored_value_cost__gt=0), name="scheduling_template_stored_cost_positive"),
            models.CheckConstraint(
                condition=(
                    models.Q(category="private", default_capacity=1)
                    | models.Q(category__in=["small_group", "group"], default_capacity__gt=1)
                ),
                name="scheduling_template_category_capacity",
            ),
            models.CheckConstraint(
                condition=models.Q(category__in=["private", "small_group", "group"]),
                name="scheduling_template_category_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(difficulty__in=["beginner", "intermediate", "advanced"]),
                name="scheduling_template_difficulty_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="scheduling_template_status_valid",
            ),
        ]
        indexes = [models.Index(fields=["company", "status"], name="sched_template_tenant_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        if self.cover and "://" in self.cover:
            raise ValidationError({"cover": "课程封面必须使用私有媒体引用，不能保存外部 URL。"})


class CourseSchedule(models.Model):
    class CreationMode(models.TextChoices):
        SINGLE = "single", "单次"
        RECURRING = "recurring", "周期生成"

    class Status(models.TextChoices):
        DRAFT = "draft", "草稿"
        PUBLISHED = "published", "已发布"
        CANCELLED = "cancelled", "已取消"
        COMPLETED = "completed", "已完成"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="course_schedules")
    store = models.ForeignKey("venues.Store", on_delete=models.PROTECT, related_name="course_schedules")
    room = models.ForeignKey("venues.Room", on_delete=models.PROTECT, related_name="course_schedules")
    course_template = models.ForeignKey(CourseTemplate, on_delete=models.PROTECT, related_name="schedules")
    course_name_snapshot = models.CharField(max_length=120)
    category_snapshot = models.CharField(max_length=20, choices=CourseTemplate.Category.choices)
    trainer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="teaching_schedules")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    count_cost_snapshot = models.PositiveIntegerField(default=0)
    stored_value_cost_snapshot = models.PositiveBigIntegerField(default=0)
    booking_deadline = models.DateTimeField(null=True, blank=True)
    creation_mode = models.CharField(max_length=16, choices=CreationMode.choices, default=CreationMode.SINGLE)
    recurring_batch_key = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="created_course_schedules",
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_course_schedules",
    )
    cancellation_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(starts_at__lt=models.F("ends_at")), name="scheduling_v2_schedule_time_order"),
            models.CheckConstraint(condition=models.Q(capacity__gt=0), name="scheduling_v2_schedule_capacity_positive"),
            models.CheckConstraint(
                condition=(models.Q(booking_deadline__isnull=True) | models.Q(booking_deadline__lte=models.F("starts_at"))),
                name="scheduling_v2_booking_deadline_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)
                    | models.Q(
                        status__in=["draft", "published", "completed"],
                        cancelled_at__isnull=True,
                        cancelled_by__isnull=True,
                        cancellation_reason="",
                    )
                ),
                name="scheduling_v2_cancel_fields",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="completed", completed_at__isnull=False)
                    | models.Q(status__in=["draft", "published", "cancelled"], completed_at__isnull=True)
                ),
                name="scheduling_v2_complete_fields",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["draft", "published", "cancelled", "completed"]),
                name="scheduling_v2_schedule_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(category_snapshot__in=["private", "small_group", "group"]),
                name="scheduling_v2_schedule_category_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(creation_mode__in=["single", "recurring"]),
                name="scheduling_v2_creation_mode_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(category_snapshot="private", capacity=1)
                    | models.Q(category_snapshot__in=["small_group", "group"], capacity__gt=1)
                ),
                name="scheduling_v2_category_capacity",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "store", "status", "starts_at"], name="sched_v2_store_time_idx"),
            models.Index(fields=["company", "trainer", "status", "starts_at"], name="sched_v2_trainer_time_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        errors: dict[str, str] = {}
        if self.store_id and self.store.company_id != self.company_id:
            errors["store"] = "门店必须属于场次公司。"
        if self.room_id and self.room.store_id != self.store_id:
            errors["room"] = "教室必须属于场次门店。"
        if self.course_template_id and self.course_template.company_id != self.company_id:
            errors["course_template"] = "课程模板必须属于场次公司。"
        if self.trainer_id and (
            self.trainer.platform_role != self.trainer.PlatformRole.TRAINER
            or self.trainer.company_id != self.company_id
        ):
            errors["trainer"] = "授课训练师必须是同公司训练师。"
        if self.room_id and self.capacity > self.room.capacity:
            errors["capacity"] = "场次容量不能超过教室容量。"
        if self.category_snapshot == CourseTemplate.Category.PRIVATE and self.capacity != 1:
            errors["capacity"] = "私教场次容量必须为 1。"
        if errors:
            raise ValidationError(errors)


class Booking(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "已预约"
        CANCELLED = "cancelled", "已取消"

    class HoldType(models.TextChoices):
        NONE = "none", "无需预占"
        COUNT = "count", "次数"
        STORED_VALUE = "stored_value", "金额"

    class HoldStatus(models.TextChoices):
        NONE = "none", "无需预占"
        HELD = "held", "持有中"
        RELEASED = "released", "已释放"
        CONSUMED = "consumed", "已核销"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="bookings")
    schedule = models.ForeignKey(CourseSchedule, on_delete=models.PROTECT, related_name="bookings")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.PROTECT, related_name="bookings")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.BOOKED)
    hold_type = models.CharField(max_length=16, choices=HoldType.choices, default=HoldType.NONE)
    hold_value = models.PositiveBigIntegerField(default=0)
    hold_status = models.CharField(max_length=16, choices=HoldStatus.choices, default=HoldStatus.NONE)
    booked_at = models.DateTimeField(auto_now_add=True)
    booked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="created_bookings",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_bookings",
    )
    cancellation_reason = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["schedule", "student"], name="scheduling_booking_schedule_student_uniq"),
            models.CheckConstraint(
                condition=(
                    models.Q(status="booked", cancelled_at__isnull=True, cancelled_by__isnull=True, cancellation_reason="")
                    | models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)
                ),
                name="scheduling_booking_cancel_fields",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(hold_type="none", hold_value=0, hold_status="none")
                    | models.Q(hold_type__in=["count", "stored_value"], hold_value__gt=0, hold_status__in=["held", "released", "consumed"])
                ),
                name="scheduling_booking_hold_shape",
            ),
        ]
        indexes = [
            models.Index(fields=["company", "student", "status"], name="sched_booking_student_idx"),
            models.Index(fields=["schedule", "status"], name="sched_booking_capacity_idx"),
        ]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        if self.schedule_id and self.student_id and (
            self.schedule.company_id != self.company_id or self.student.company_id != self.company_id
        ):
            raise ValidationError({"company": "预约、场次和学员必须属于同一公司。"})


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "出勤"
        LATE = "late", "迟到"
        ABSENT = "absent", "缺席"
        LEAVE = "leave", "请假"

    booking = models.OneToOneField(Booking, on_delete=models.PROTECT, related_name="attendance")
    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="attendance_records")
    schedule = models.ForeignKey(CourseSchedule, on_delete=models.PROTECT, related_name="attendance_records")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.PROTECT, related_name="attendance_records")
    status = models.CharField(max_length=16, choices=Status.choices)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    operated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="operated_attendance")
    deduction_type = models.CharField(max_length=16, choices=Booking.HoldType.choices, default=Booking.HoldType.NONE)
    deduction_value = models.PositiveBigIntegerField(default=0)
    deducted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(status__in=["present", "late"], checked_in_at__isnull=False)
                    | models.Q(status__in=["absent", "leave"], checked_in_at__isnull=True)
                ),
                name="scheduling_attendance_checkin_shape",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(deduction_type="none", deduction_value=0, deducted_at__isnull=True)
                    | models.Q(deduction_type__in=["count", "stored_value"], deduction_value__gt=0, deducted_at__isnull=False)
                ),
                name="scheduling_attendance_deduction_shape",
            ),
        ]
        indexes = [models.Index(fields=["company", "student", "status"], name="sched_attendance_student_idx")]

    def clean(self) -> None:
        from django.core.exceptions import ValidationError

        if self.booking_id and (
            self.booking.company_id != self.company_id
            or self.booking.schedule_id != self.schedule_id
            or self.booking.student_id != self.student_id
        ):
            raise ValidationError("签到必须与预约的公司、场次和学员一致。")


class CourseScheduleStatusChange(models.Model):
    class Kind(models.TextChoices):
        PUBLISH = "publish", "发布"
        CANCEL = "cancel", "取消"
        COMPLETE = "complete", "完成"

    class Source(models.TextChoices):
        USER = "user", "人工操作"
        SYSTEM = "system", "系统自动收口"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="schedule_status_changes")
    schedule = models.ForeignKey(CourseSchedule, on_delete=models.PROTECT, related_name="status_changes")
    kind = models.CharField(max_length=16, choices=Kind.choices)
    before_status = models.CharField(max_length=16, choices=CourseSchedule.Status.choices)
    after_status = models.CharField(max_length=16, choices=CourseSchedule.Status.choices)
    source = models.CharField(max_length=16, choices=Source.choices, default=Source.USER)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="schedule_status_changes",
    )
    reason = models.TextField(blank=True, default="")
    operated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["operated_at", "id"]
        indexes = [models.Index(fields=["company", "schedule", "operated_at"], name="sched_status_change_idx")]


class BookingStatusChange(models.Model):
    class Kind(models.TextChoices):
        CREATE = "create", "创建"
        CANCEL = "cancel", "取消"
        RESTORE = "restore", "恢复"
        SCHEDULE_CANCEL = "schedule_cancel", "场次取消"

    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="booking_status_changes")
    booking = models.ForeignKey(Booking, on_delete=models.PROTECT, related_name="status_changes")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    before_status = models.CharField(max_length=16, choices=Booking.Status.choices, null=True, blank=True)
    after_status = models.CharField(max_length=16, choices=Booking.Status.choices)
    hold_change = models.JSONField(default=dict)
    reason = models.TextField(blank=True, default="")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="booking_status_changes")
    operated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["operated_at", "id"]
        indexes = [models.Index(fields=["company", "booking", "operated_at"], name="sched_booking_change_idx")]


class AttendanceCorrection(models.Model):
    company = models.ForeignKey("venues.Company", on_delete=models.PROTECT, related_name="attendance_corrections")
    attendance = models.ForeignKey(Attendance, on_delete=models.PROTECT, related_name="corrections")
    before_snapshot = models.JSONField()
    after_snapshot = models.JSONField()
    reason = models.TextField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="attendance_corrections")
    corrected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["corrected_at", "id"]
        constraints = [
            models.CheckConstraint(condition=~models.Q(reason=""), name="scheduling_attendance_correction_reason"),
        ]
        indexes = [models.Index(fields=["company", "attendance", "corrected_at"], name="sched_attend_correct_idx")]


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
    participants = models.ManyToManyField(
        "people.Member",
        through="CourseParticipant",
        related_name="participating_courses",
    )
    venue = models.ForeignKey(
        "venues.Venue",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    title = models.CharField(max_length=120, default="私教课程")
    description = models.TextField(blank=True, default="")
    practice_reminder = models.TextField(blank=True, default="")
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


class CourseParticipant(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "已预约"
        CANCELLED = "cancelled", "已取消"

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="participant_links",
    )
    member = models.ForeignKey(
        "people.Member",
        on_delete=models.PROTECT,
        related_name="course_participations",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.BOOKED)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cancelled_legacy_course_participations",
    )
    cancellation_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "member"],
                name="scheduling_course_participant_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="booked", cancelled_at__isnull=True, cancelled_by__isnull=True, cancellation_reason="")
                    | models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)
                ),
                name="scheduling_legacy_booking_cancel_fields",
            ),
        ]
        indexes = [
            models.Index(
                fields=["member", "course"],
                name="sched_part_member_course_idx",
            ),
        ]


class CourseMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", "图片"
        VIDEO = "video", "视频"

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="media_items",
    )
    media_type = models.CharField(max_length=16, choices=MediaType.choices)
    storage_key = models.CharField(max_length=255, unique=True)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="uploaded_course_media",
    )
    sort_order = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(media_type__in=["image", "video"]),
                name="scheduling_media_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(file_size__gte=0),
                name="scheduling_media_size_nonnegative",
            ),
            models.CheckConstraint(
                condition=models.Q(sort_order__gte=0),
                name="scheduling_media_order_nonnegative",
            ),
        ]
        indexes = [
            models.Index(
                fields=["course", "sort_order", "created_at", "id"],
                name="sched_media_course_order_idx",
            ),
        ]
