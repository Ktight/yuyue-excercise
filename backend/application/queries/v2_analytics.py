from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any

from django.db.models import Avg, Count, Max, Q
from django.db.models.functions import TruncMonth, TruncWeek
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.analytics.models import AlertReceipt
from apps.people.models import (
    MembershipEntitlement,
    MembershipEntitlementChange,
    StudentProfile,
)
from apps.scheduling.models import Attendance, Booking, CourseSchedule
from apps.training.models import ClassRecord, TrainingPlan
from apps.venues.models import Room, Store


WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
MANAGEMENT_ROLES = {
    UserAccount.PlatformRole.SUPER_ADMIN,
    UserAccount.PlatformRole.COMPANY_ADMIN,
    UserAccount.PlatformRole.STORE_MANAGER,
}


def _aware_start(value: date) -> datetime:
    return timezone.make_aware(datetime.combine(value, time.min))


def dashboard_period(
    *, start_date: date | None, end_date: date | None, today: date | None = None,
) -> tuple[date, date, datetime, datetime]:
    today = today or timezone.localdate()
    end_date = end_date or today
    start_date = start_date or end_date.replace(day=1)
    if start_date > end_date:
        raise ValueError("date_order")
    if end_date > today:
        raise ValueError("future_end_date")
    if (end_date - start_date).days > 365:
        raise ValueError("date_range_too_large")
    return start_date, end_date, _aware_start(start_date), _aware_start(end_date + timedelta(days=1))


def _rounded(value: Any) -> float | None:
    return None if value is None else round(float(value), 1)


def _rate(present: int, late: int, absent: int, leave: int) -> float | None:
    total = present + late + absent + leave
    return None if total == 0 else round((present + late) * 100 / total, 1)


def _attendance_summary(queryset) -> dict[str, int | float | None]:
    values = queryset.aggregate(
        present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
        late=Count("id", filter=Q(status=Attendance.Status.LATE)),
        absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
        leave=Count("id", filter=Q(status=Attendance.Status.LEAVE)),
    )
    values["total"] = sum(values[name] for name in ("present", "late", "absent", "leave"))
    values["attendance_rate"] = _rate(
        values["present"], values["late"], values["absent"], values["leave"],
    )
    return values


def _scope_students(actor: UserAccount):
    queryset = StudentProfile.objects.select_related("account", "home_store", "primary_trainer")
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(home_store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(primary_trainer_id=actor.id)
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(account_id=actor.id)
    return queryset.none()


def _scope_schedules(actor: UserAccount):
    queryset = CourseSchedule.objects.select_related("store", "room", "trainer", "course_template")
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(trainer_id=actor.id)
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(bookings__student__account_id=actor.id).distinct()
    return queryset.none()


def _scope_stores(actor: UserAccount):
    queryset = Store.objects.select_related("company")
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(id=actor.primary_store_id)
    return queryset


def _management_scope(actor: UserAccount) -> dict[str, str | None]:
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return {"type": "platform", "company_id": None, "store_id": None}
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return {"type": "company", "company_id": str(actor.company_id), "store_id": None}
    return {
        "type": "store", "company_id": str(actor.company_id),
        "store_id": str(actor.primary_store_id),
    }


def _month_points(students, start_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    rows = students.filter(created_at__gte=start_at, created_at__lt=end_at).annotate(
        month=TruncMonth("created_at", tzinfo=timezone.get_current_timezone()),
    ).values("month").annotate(count=Count("id")).order_by("month")
    return [{"month": row["month"].date().isoformat()[:7], "count": row["count"]} for row in rows]


def _business_minutes(store: Store, room_count: int, start_date: date, end_date: date) -> int:
    if store.status != Store.Status.ACTIVE or room_count == 0:
        return 0
    total = 0
    current = start_date
    while current <= end_date:
        for slot in store.weekly_business_hours.get(WEEKDAY_KEYS[current.weekday()], []):
            start_hour, start_minute = (int(part) for part in slot["start"].split(":"))
            end_hour, end_minute = (int(part) for part in slot["end"].split(":"))
            total += (end_hour * 60 + end_minute) - (start_hour * 60 + start_minute)
        current += timedelta(days=1)
    return total * room_count


def _membership_consumption(students, start_at: datetime, end_at: datetime) -> dict[str, int]:
    changes = MembershipEntitlementChange.objects.filter(
        entitlement__student__in=students,
        kind__in=[
            MembershipEntitlementChange.Kind.ATTENDANCE_DEDUCTION,
            MembershipEntitlementChange.Kind.ATTENDANCE_CORRECTION,
        ],
        operated_at__gte=start_at,
        operated_at__lt=end_at,
    ).values("before_snapshot", "after_snapshot")
    count_units = 0
    stored_value_cents = 0
    for change in changes:
        before = change["before_snapshot"] or {}
        after = change["after_snapshot"] or {}
        kind = after.get("kind") or before.get("kind")
        delta = int(before.get("balance", 0)) - int(after.get("balance", 0))
        if kind == MembershipEntitlement.Kind.COUNT:
            count_units += delta
        elif kind == MembershipEntitlement.Kind.STORED_VALUE:
            stored_value_cents += delta
    return {"count_units": count_units, "stored_value_cents": stored_value_cents}


def _store_metrics(
    actor: UserAccount, start_date: date, end_date: date,
    start_at: datetime, end_at: datetime,
) -> list[dict[str, Any]]:
    stores = list(_scope_stores(actor).order_by("company_id", "name", "id"))
    store_ids = [item.id for item in stores]
    course_rows = {
        row["store_id"]: row["count"]
        for row in CourseSchedule.objects.filter(
            store_id__in=store_ids,
            status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
            starts_at__gte=start_at, starts_at__lt=end_at,
        ).values("store_id").annotate(count=Count("id"))
    }
    booking_rows = {
        row["schedule__store_id"]: row["count"]
        for row in Booking.objects.filter(
            schedule__store_id__in=store_ids,
            schedule__status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
            schedule__starts_at__gte=start_at, schedule__starts_at__lt=end_at,
            status=Booking.Status.BOOKED,
        ).values("schedule__store_id").annotate(count=Count("id"))
    }
    attendance_rows = {
        row["schedule__store_id"]: row
        for row in Attendance.objects.filter(
            schedule__store_id__in=store_ids,
            schedule__status=CourseSchedule.Status.COMPLETED,
            schedule__starts_at__gte=start_at, schedule__starts_at__lt=end_at,
        ).values("schedule__store_id").annotate(
            present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
            late=Count("id", filter=Q(status=Attendance.Status.LATE)),
            absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
            leave=Count("id", filter=Q(status=Attendance.Status.LEAVE)),
        )
    }
    room_counts = dict(Room.objects.filter(
        store_id__in=store_ids, status=Room.Status.ACTIVE,
    ).values_list("store_id").annotate(count=Count("id")))
    occupied_minutes: dict[int, int] = defaultdict(int)
    for row in CourseSchedule.objects.filter(
        store_id__in=store_ids,
        starts_at__gte=start_at, starts_at__lt=end_at,
    ).exclude(status=CourseSchedule.Status.CANCELLED).values("store_id", "starts_at", "ends_at"):
        occupied_minutes[row["store_id"]] += max(
            0, int((row["ends_at"] - row["starts_at"]).total_seconds() // 60),
        )
    result = []
    for store in stores:
        attendance = attendance_rows.get(store.id, {})
        denominator = _business_minutes(
            store, room_counts.get(store.id, 0), start_date, end_date,
        )
        result.append({
            "store_id": str(store.id),
            "company_id": str(store.company_id),
            "name": store.name,
            "course_count": course_rows.get(store.id, 0),
            "booking_count": booking_rows.get(store.id, 0),
            "attendance_rate": _rate(
                attendance.get("present", 0), attendance.get("late", 0),
                attendance.get("absent", 0), attendance.get("leave", 0),
            ),
            "occupied_minutes": occupied_minutes.get(store.id, 0),
            "available_room_minutes": denominator,
            "utilization_rate": None if denominator == 0 else round(
                occupied_minutes.get(store.id, 0) * 100 / denominator, 1,
            ),
        })
    return result


def _trainer_ranking(actor: UserAccount, start_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    schedules = _scope_schedules(actor).filter(
        status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
        starts_at__gte=start_at, starts_at__lt=end_at,
    )
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        record_scope = Q(store_id=actor.primary_store_id)
    elif actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        record_scope = Q()
    else:
        record_scope = Q(company_id=actor.company_id)
    course_rows = {
        row["trainer_id"]: row
        for row in schedules.values("trainer_id", "trainer__name").annotate(
            course_count=Count("id"),
        )
    }
    record_rows = {
        row["trainer_id"]: row
        for row in ClassRecord.objects.filter(
            record_scope,
            status=ClassRecord.Status.COMPLETED,
            class_date__gte=start_at.date(), class_date__lt=end_at.date(),
        ).values("trainer_id", "trainer__name").annotate(
            service_student_count=Count("student_id", distinct=True),
            average_rating=Avg("completion_rating"),
        )
    }
    trainer_ids = set(course_rows) | set(record_rows)
    result = []
    for trainer_id in trainer_ids:
        course = course_rows.get(trainer_id, {})
        record = record_rows.get(trainer_id, {})
        result.append({
            "trainer_id": str(trainer_id),
            "name": course.get("trainer__name") or record.get("trainer__name") or "",
            "course_count": course.get("course_count", 0),
            "service_student_count": record.get("service_student_count", 0),
            "average_rating": _rounded(record.get("average_rating")),
        })
    return sorted(result, key=lambda item: (-item["course_count"], item["trainer_id"]))


def get_management_dashboard(
    actor: UserAccount, *, start_date: date, end_date: date,
    start_at: datetime, end_at: datetime,
) -> dict[str, Any]:
    students = _scope_students(actor)
    schedules = _scope_schedules(actor)
    reportable_schedules = schedules.filter(
        status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
        starts_at__gte=start_at, starts_at__lt=end_at,
    )
    attendance = Attendance.objects.filter(
        schedule__in=schedules,
        schedule__status=CourseSchedule.Status.COMPLETED,
        schedule__starts_at__gte=start_at,
        schedule__starts_at__lt=end_at,
    )
    active_start = _aware_start(end_date - timedelta(days=29))
    active_ids = Attendance.objects.filter(
        student__in=students,
        status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        schedule__status=CourseSchedule.Status.COMPLETED,
        schedule__starts_at__gte=active_start,
        schedule__starts_at__lt=end_at,
    ).values("student_id")
    summary = {
        "student_total": students.count(),
        "active_student_count": students.filter(
            status=StudentProfile.Status.ACTIVE,
            account__status=UserAccount.Status.ACTIVE,
            id__in=active_ids,
        ).count(),
        "new_student_count": students.filter(created_at__gte=start_at, created_at__lt=end_at).count(),
        "course_count": reportable_schedules.count(),
        "booking_count": Booking.objects.filter(
            schedule__in=reportable_schedules, status=Booking.Status.BOOKED,
        ).count(),
        "attendance": _attendance_summary(attendance),
    }
    return {
        "kind": "management",
        "role": actor.platform_role,
        "scope": _management_scope(actor),
        "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        "summary": summary,
        "new_students_by_month": _month_points(students, start_at, end_at),
        "stores": _store_metrics(actor, start_date, end_date, start_at, end_at),
        "trainer_ranking": _trainer_ranking(actor, start_at, end_at),
        "membership_consumption": _membership_consumption(students, start_at, end_at),
    }


def _rating_trend(records) -> list[dict[str, Any]]:
    rows = records.exclude(completion_rating__isnull=True).annotate(
        week=TruncWeek("class_date"),
    ).values("week").annotate(average_rating=Avg("completion_rating")).order_by("week")
    return [{"week_start": row["week"].isoformat(), "average_rating": _rounded(row["average_rating"])} for row in rows]


def _student_attendance_rows(students, start_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    student_items = {item.id: item for item in students}
    rows = Attendance.objects.filter(
        student_id__in=student_items,
        schedule__status=CourseSchedule.Status.COMPLETED,
        schedule__starts_at__gte=start_at,
        schedule__starts_at__lt=end_at,
    ).values("student_id").annotate(
        present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
        late=Count("id", filter=Q(status=Attendance.Status.LATE)),
        absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
        leave=Count("id", filter=Q(status=Attendance.Status.LEAVE)),
    )
    result = []
    for row in rows:
        student = student_items[row["student_id"]]
        result.append({
            "student_id": str(student.id), "name": student.account.name,
            "attendance_rate": _rate(row["present"], row["late"], row["absent"], row["leave"]),
            "attendance_total": row["present"] + row["late"] + row["absent"] + row["leave"],
        })
    return sorted(
        result,
        key=lambda item: (item["attendance_rate"] is None, -(item["attendance_rate"] or 0), item["student_id"]),
    )


def get_trainer_dashboard(
    actor: UserAccount, *, start_date: date, end_date: date,
    start_at: datetime, end_at: datetime, now: datetime,
) -> dict[str, Any]:
    schedules = CourseSchedule.objects.filter(
        trainer_id=actor.id,
        status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
        starts_at__gte=start_at, starts_at__lt=end_at,
    )
    records = ClassRecord.objects.filter(
        trainer_id=actor.id, status=ClassRecord.Status.COMPLETED,
        class_date__gte=start_date, class_date__lte=end_date,
    )
    responsible_students = list(_scope_students(actor).filter(
        status=StudentProfile.Status.ACTIVE,
    ).order_by("id"))
    today = timezone.localtime(now).date()
    today_start = _aware_start(today)
    today_end = _aware_start(today + timedelta(days=1))
    return {
        "kind": "trainer",
        "role": actor.platform_role,
        "scope": {"type": "trainer", "trainer_id": str(actor.id), "company_id": str(actor.company_id)},
        "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        "summary": {
            "course_count": schedules.count(),
            "service_student_count": records.values("student_id").distinct().count(),
            "average_rating": _rounded(records.aggregate(value=Avg("completion_rating"))["value"]),
            "responsible_student_count": len(responsible_students),
        },
        "rating_trend": _rating_trend(records),
        "student_attendance": _student_attendance_rows(responsible_students, start_at, end_at),
        "today_courses": [
            {
                "schedule_id": str(item.id), "name": item.course_name_snapshot,
                "store_id": str(item.store_id), "store_name": item.store.name,
                "starts_at": item.starts_at.isoformat(), "ends_at": item.ends_at.isoformat(),
                "status": item.status,
            }
            for item in CourseSchedule.objects.select_related("store").filter(
                trainer_id=actor.id,
                status__in=[CourseSchedule.Status.PUBLISHED, CourseSchedule.Status.COMPLETED],
                starts_at__gte=today_start, starts_at__lt=today_end,
            ).order_by("starts_at", "id")
        ],
        "recent_records": [
            {
                "record_id": str(item.id), "student_id": str(item.student_id),
                "student_name": item.student.account.name, "class_date": item.class_date.isoformat(),
                "theme": item.theme, "completion_rating": item.completion_rating,
            }
            for item in records.select_related("student__account").order_by("-class_date", "-id")[:10]
        ],
    }


def get_student_dashboard(
    actor: UserAccount, *, start_date: date, end_date: date,
    start_at: datetime, end_at: datetime, now: datetime,
) -> dict[str, Any]:
    student = StudentProfile.objects.select_related("account", "home_store").get(account_id=actor.id)
    records = ClassRecord.objects.filter(
        student=student, status=ClassRecord.Status.COMPLETED,
        class_date__gte=start_date, class_date__lte=end_date,
    )
    attendance = Attendance.objects.filter(
        student=student, schedule__status=CourseSchedule.Status.COMPLETED,
        schedule__starts_at__gte=start_at, schedule__starts_at__lt=end_at,
    )
    next_booking = Booking.objects.select_related(
        "schedule", "schedule__store", "schedule__trainer",
    ).filter(
        student=student, status=Booking.Status.BOOKED,
        schedule__status=CourseSchedule.Status.PUBLISHED,
        schedule__starts_at__gte=now,
    ).order_by("schedule__starts_at", "id").first()
    active_plan = TrainingPlan.objects.filter(
        model_version=TrainingPlan.ModelVersion.V2,
        student=student,
        status=TrainingPlan.Status.ACTIVE,
    ).first()
    return {
        "kind": "student",
        "role": actor.platform_role,
        "scope": {"type": "student", "student_id": str(student.id), "company_id": str(student.company_id)},
        "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        "summary": {
            "completed_record_count": records.count(),
            "average_rating": _rounded(records.aggregate(value=Avg("completion_rating"))["value"]),
            "attendance": _attendance_summary(attendance),
        },
        "rating_trend": _rating_trend(records),
        "next_booking": None if next_booking is None else {
            "booking_id": str(next_booking.id), "schedule_id": str(next_booking.schedule_id),
            "name": next_booking.schedule.course_name_snapshot,
            "store_name": next_booking.schedule.store.name,
            "trainer_name": next_booking.schedule.trainer.name,
            "starts_at": next_booking.schedule.starts_at.isoformat(),
            "ends_at": next_booking.schedule.ends_at.isoformat(),
        },
        "active_plan": None if active_plan is None else {
            "plan_id": str(active_plan.id), "title": active_plan.title,
            "start_date": active_plan.start_date.isoformat(),
            "end_date": active_plan.end_date.isoformat(),
            "status": active_plan.status,
        },
    }


def get_dashboard(
    actor: UserAccount, *, start_date: date | None = None,
    end_date: date | None = None, now: datetime | None = None,
) -> dict[str, Any]:
    now = now or timezone.now()
    values = dashboard_period(
        start_date=start_date, end_date=end_date, today=timezone.localtime(now).date(),
    )
    start_date, end_date, start_at, end_at = values
    if actor.platform_role in MANAGEMENT_ROLES:
        return get_management_dashboard(
            actor, start_date=start_date, end_date=end_date,
            start_at=start_at, end_at=end_at,
        )
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return get_trainer_dashboard(
            actor, start_date=start_date, end_date=end_date,
            start_at=start_at, end_at=end_at, now=now,
        )
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return get_student_dashboard(
            actor, start_date=start_date, end_date=end_date,
            start_at=start_at, end_at=end_at, now=now,
        )
    raise ValueError("unsupported_role")


def _alert(
    *, alert_type: str, subject_type: str, subject_id: int,
    trigger_window: str, severity: str, message: str, link: str,
) -> dict[str, Any]:
    key = f"{alert_type}:{subject_type}:{subject_id}:{trigger_window}"
    return {
        "key": key, "type": alert_type, "severity": severity,
        "subject": {"type": subject_type, "id": str(subject_id)},
        "trigger_window": trigger_window, "message": message, "link": link,
    }


def _student_link(actor: UserAccount, student_id: int) -> str:
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return f"/trainer/students/{student_id}"
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return "/student/membership"
    return f"/admin/students/{student_id}"


def derive_alerts(
    actor: UserAccount, *, now: datetime | None = None, include_ignored: bool = False,
) -> list[dict[str, Any]]:
    now = now or timezone.now()
    local_now = timezone.localtime(now)
    today = local_now.date()
    deadline = today + timedelta(days=7)
    result: list[dict[str, Any]] = []

    if actor.platform_role in {
        UserAccount.PlatformRole.COMPANY_ADMIN,
        UserAccount.PlatformRole.STORE_MANAGER,
        UserAccount.PlatformRole.TRAINER,
        UserAccount.PlatformRole.STUDENT,
    }:
        students = _scope_students(actor).filter(status=StudentProfile.Status.ACTIVE)
        for entitlement in MembershipEntitlement.objects.select_related(
            "student__account",
        ).filter(student__in=students, expires_on__gte=today, expires_on__lte=deadline).order_by("student_id"):
            trigger = f"from-{(entitlement.expires_on - timedelta(days=7)).isoformat()}"
            result.append(_alert(
                alert_type="membership_expiring", subject_type="student",
                subject_id=entitlement.student_id, trigger_window=trigger,
                severity="warning",
                message=f"{entitlement.student.account.name}的会员权益将于{entitlement.expires_on.isoformat()}到期",
                link=_student_link(actor, entitlement.student_id),
            ))

    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        responsible = list(_scope_students(actor).filter(
            status=StudentProfile.Status.ACTIVE,
            account__status=UserAccount.Status.ACTIVE,
        ).order_by("id"))
        student_ids = [item.id for item in responsible]
        latest = {
            row["student_id"]: row["last_at"]
            for row in Attendance.objects.filter(
                student_id__in=student_ids,
                status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
                schedule__status=CourseSchedule.Status.COMPLETED,
            ).values("student_id").annotate(last_at=Max("schedule__starts_at"))
        }
        for student in responsible:
            last_at = latest.get(student.id)
            reference_date = (
                timezone.localtime(last_at).date()
                if last_at is not None
                else timezone.localtime(student.created_at).date()
            )
            if (today - reference_date).days > 14:
                result.append(_alert(
                    alert_type="student_inactive", subject_type="student",
                    subject_id=student.id, trigger_window=f"after-{reference_date.isoformat()}",
                    severity="danger",
                    message=f"{student.account.name}已连续14个完整自然日未训练",
                    link=_student_link(actor, student.id),
                ))
        for plan in TrainingPlan.objects.select_related("student__account").filter(
            model_version=TrainingPlan.ModelVersion.V2,
            trainer_id=actor.id,
            status=TrainingPlan.Status.ACTIVE,
            end_date__gte=today,
            end_date__lte=deadline,
        ).order_by("student_id", "id"):
            result.append(_alert(
                alert_type="plan_expiring", subject_type="training_plan",
                subject_id=plan.id,
                trigger_window=f"from-{(plan.end_date - timedelta(days=7)).isoformat()}",
                severity="warning",
                message=f"{plan.student.account.name}的训练规划将于{plan.end_date.isoformat()}到期",
                link=_student_link(actor, plan.student_id),
            ))
        draft_before = now - timedelta(hours=24)
        for record in ClassRecord.objects.select_related("student__account", "schedule").filter(
            trainer_id=actor.id,
            status=ClassRecord.Status.DRAFT,
            schedule__ends_at__lte=draft_before,
        ).order_by("schedule__ends_at", "id"):
            trigger = f"after-{timezone.localtime(record.schedule.ends_at).strftime('%Y%m%dt%H%M%S')}"
            result.append(_alert(
                alert_type="class_record_draft", subject_type="class_record",
                subject_id=record.id, trigger_window=trigger,
                severity="info",
                message=f"{record.student.account.name}的课时档案已超过24小时仍为草稿",
                link=f"/trainer/records/{record.id}/edit",
            ))

    receipts = {
        item.alert_key: item.status
        for item in AlertReceipt.objects.filter(
            account=actor, alert_key__in=[item["key"] for item in result],
        )
    }
    visible = []
    for item in result:
        status = receipts.get(item["key"])
        if status == AlertReceipt.Status.IGNORED and not include_ignored:
            continue
        item["disposition"] = status or "unread"
        visible.append(item)
    priority = {"danger": 0, "warning": 1, "info": 2}
    return sorted(visible, key=lambda item: (priority[item["severity"]], item["key"]))


def get_alerts(
    actor: UserAccount, *, disposition: str = "all", now: datetime | None = None,
) -> dict[str, Any]:
    alerts = derive_alerts(actor, now=now)
    unread_count = sum(item["disposition"] == "unread" for item in alerts)
    if disposition != "all":
        alerts = [item for item in alerts if item["disposition"] == disposition]
    return {
        "results": alerts,
        "unread_count": unread_count,
    }
