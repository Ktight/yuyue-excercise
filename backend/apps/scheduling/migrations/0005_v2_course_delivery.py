import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0003_v2_identity_scope"),
        ("people", "0003_v2_student_membership"),
        ("scheduling", "0004_course_participants"),
        ("venues", "0003_company_store_room"),
    ]

    operations = [
        migrations.AddField(model_name="courseparticipant", name="status", field=models.CharField(choices=[("booked", "已预约"), ("cancelled", "已取消")], default="booked", max_length=16)),
        migrations.AddField(model_name="courseparticipant", name="cancelled_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="courseparticipant", name="cancellation_reason", field=models.TextField(blank=True, default="")),
        migrations.AddField(
            model_name="courseparticipant",
            name="cancelled_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="cancelled_legacy_course_participations", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name="courseparticipant",
            constraint=models.CheckConstraint(
                condition=(models.Q(status="booked", cancelled_at__isnull=True, cancelled_by__isnull=True, cancellation_reason="") | models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)),
                name="scheduling_legacy_booking_cancel_fields",
            ),
        ),
        migrations.CreateModel(
            name="CourseTemplate",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120)),
                ("category", models.CharField(choices=[("private", "私教"), ("small_group", "小班课"), ("group", "团课")], max_length=20)),
                ("default_duration_minutes", models.PositiveIntegerField()),
                ("default_capacity", models.PositiveIntegerField()),
                ("difficulty", models.CharField(choices=[("beginner", "初级"), ("intermediate", "中级"), ("advanced", "高级")], max_length=20)),
                ("description", models.TextField(blank=True, default="")),
                ("cover", models.CharField(blank=True, default="", max_length=1024)),
                ("count_cost", models.PositiveIntegerField(default=0)),
                ("stored_value_cost", models.PositiveBigIntegerField(default=0)),
                ("status", models.CharField(choices=[("active", "启用"), ("disabled", "停用")], default="active", max_length=16)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_templates", to="venues.company")),
            ],
            options={
                "indexes": [models.Index(fields=["company", "status"], name="sched_template_tenant_idx")],
                "constraints": [
                    models.UniqueConstraint(fields=("company", "name"), name="scheduling_template_company_name_uniq"),
                    models.CheckConstraint(condition=models.Q(default_duration_minutes__gt=0), name="scheduling_template_duration_positive"),
                    models.CheckConstraint(condition=models.Q(default_capacity__gt=0), name="scheduling_template_capacity_positive"),
                    models.CheckConstraint(condition=(~models.Q(category="private") | models.Q(default_capacity=1)), name="scheduling_private_template_capacity_one"),
                ],
            },
        ),
        migrations.CreateModel(
            name="CourseSchedule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("course_name_snapshot", models.CharField(max_length=120)),
                ("category_snapshot", models.CharField(choices=[("private", "私教"), ("small_group", "小班课"), ("group", "团课")], max_length=20)),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("capacity", models.PositiveIntegerField()),
                ("count_cost_snapshot", models.PositiveIntegerField(default=0)),
                ("stored_value_cost_snapshot", models.PositiveBigIntegerField(default=0)),
                ("booking_deadline", models.DateTimeField(blank=True, null=True)),
                ("creation_mode", models.CharField(choices=[("single", "单次"), ("recurring", "周期生成")], default="single", max_length=16)),
                ("recurring_batch_key", models.CharField(blank=True, default="", max_length=64)),
                ("status", models.CharField(choices=[("draft", "草稿"), ("published", "已发布"), ("cancelled", "已取消"), ("completed", "已完成")], default="draft", max_length=16)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("cancellation_reason", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="cancelled_course_schedules", to=settings.AUTH_USER_MODEL)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_schedules", to="venues.company")),
                ("course_template", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="schedules", to="scheduling.coursetemplate")),
                ("room", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_schedules", to="venues.room")),
                ("store", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_schedules", to="venues.store")),
                ("trainer", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="teaching_schedules", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["company", "store", "status", "starts_at"], name="sched_v2_store_time_idx"),
                    models.Index(fields=["company", "trainer", "status", "starts_at"], name="sched_v2_trainer_time_idx"),
                ],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(starts_at__lt=models.F("ends_at")), name="scheduling_v2_schedule_time_order"),
                    models.CheckConstraint(condition=models.Q(capacity__gt=0), name="scheduling_v2_schedule_capacity_positive"),
                    models.CheckConstraint(condition=(models.Q(booking_deadline__isnull=True) | models.Q(booking_deadline__lte=models.F("starts_at"))), name="scheduling_v2_booking_deadline_valid"),
                    models.CheckConstraint(condition=(~models.Q(status="cancelled") | models.Q(cancelled_at__isnull=False, cancelled_by__isnull=False)), name="scheduling_v2_cancel_fields"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("booked", "已预约"), ("cancelled", "已取消")], default="booked", max_length=16)),
                ("hold_type", models.CharField(choices=[("none", "无需预占"), ("count", "次数"), ("amount", "金额")], default="none", max_length=16)),
                ("hold_value", models.PositiveBigIntegerField(default=0)),
                ("hold_status", models.CharField(choices=[("none", "无需预占"), ("held", "持有中"), ("released", "已释放"), ("consumed", "已核销")], default="none", max_length=16)),
                ("booked_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("cancellation_reason", models.TextField(blank=True, default="")),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="cancelled_bookings", to=settings.AUTH_USER_MODEL)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="bookings", to="venues.company")),
                ("schedule", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="bookings", to="scheduling.courseschedule")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="bookings", to="people.studentprofile")),
            ],
            options={
                "indexes": [
                    models.Index(fields=["company", "student", "status"], name="sched_booking_student_idx"),
                    models.Index(fields=["schedule", "status"], name="sched_booking_capacity_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(fields=("schedule", "student"), name="scheduling_booking_schedule_student_uniq"),
                    models.CheckConstraint(condition=(models.Q(status="booked", cancelled_at__isnull=True, cancelled_by__isnull=True, cancellation_reason="") | models.Q(status="cancelled", cancelled_at__isnull=False, cancelled_by__isnull=False)), name="scheduling_booking_cancel_fields"),
                    models.CheckConstraint(condition=(models.Q(hold_type="none", hold_value=0, hold_status="none") | models.Q(hold_type__in=["count", "amount"], hold_value__gt=0, hold_status__in=["held", "released", "consumed"])), name="scheduling_booking_hold_shape"),
                ],
            },
        ),
        migrations.CreateModel(
            name="Attendance",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("present", "出勤"), ("late", "迟到"), ("absent", "缺席"), ("leave", "请假")], max_length=16)),
                ("checked_in_at", models.DateTimeField(blank=True, null=True)),
                ("deduction_type", models.CharField(choices=[("none", "无需预占"), ("count", "次数"), ("amount", "金额")], default="none", max_length=16)),
                ("deduction_value", models.PositiveBigIntegerField(default=0)),
                ("deducted_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("booking", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="attendance", to="scheduling.booking")),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attendance_records", to="venues.company")),
                ("operated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="operated_attendance", to=settings.AUTH_USER_MODEL)),
                ("schedule", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attendance_records", to="scheduling.courseschedule")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attendance_records", to="people.studentprofile")),
            ],
            options={
                "indexes": [models.Index(fields=["company", "student", "status"], name="sched_attendance_student_idx")],
                "constraints": [
                    models.CheckConstraint(condition=(models.Q(status__in=["present", "late"], checked_in_at__isnull=False) | models.Q(status__in=["absent", "leave"], checked_in_at__isnull=True)), name="scheduling_attendance_checkin_shape"),
                    models.CheckConstraint(condition=(models.Q(deduction_type="none", deduction_value=0, deducted_at__isnull=True) | models.Q(deduction_type__in=["count", "amount"], deduction_value__gt=0, deducted_at__isnull=False)), name="scheduling_attendance_deduction_shape"),
                ],
            },
        ),
    ]
