from datetime import date, datetime, time, timedelta
from uuid import uuid4

from django.db import IntegrityError, models, transaction
from django.db.models import Sum
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.integrity import matches_constraint
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, MembershipEntitlementChange, StudentProfile
from apps.scheduling.models import (
    Attendance,
    AttendanceCorrection,
    Booking,
    BookingStatusChange,
    CourseSchedule,
    CourseScheduleStatusChange,
    CourseTemplate,
)
from apps.venues.models import Company, Room, Store


def _one(queryset, *, resource: str, object_id: int):
    value = queryset.first()
    if value is None:
        raise NotFoundError(details={"resource": resource, "id": object_id})
    return value


def _actor(account_id: int) -> UserAccount:
    actor = _one(
        UserAccount.objects.filter(id=account_id),
        resource="account",
        object_id=account_id,
    )
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _require_active_actor(actor: UserAccount) -> UserAccount:
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _can_administer_schedule(actor: UserAccount, schedule: CourseSchedule) -> bool:
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return True
    if actor.company_id != schedule.company_id:
        return False
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return True
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return actor.primary_store_id == schedule.store_id
    return False


def _can_record_attendance(actor: UserAccount, schedule: CourseSchedule) -> bool:
    return _can_administer_schedule(actor, schedule) or (
        actor.platform_role == UserAccount.PlatformRole.TRAINER
        and actor.company_id == schedule.company_id
        and actor.id == schedule.trainer_id
    )


def _hold_for(schedule: CourseSchedule, entitlement: MembershipEntitlement) -> tuple[str, int]:
    if entitlement.kind == MembershipEntitlement.Kind.COUNT:
        if schedule.count_cost_snapshot <= 0:
            raise ConflictError(code="invalid_schedule_cost_snapshot", message="场次次数扣减快照无效。")
        return Booking.HoldType.COUNT, schedule.count_cost_snapshot
    if entitlement.kind == MembershipEntitlement.Kind.STORED_VALUE:
        if schedule.stored_value_cost_snapshot <= 0:
            raise ConflictError(code="invalid_schedule_cost_snapshot", message="场次储值扣减快照无效。")
        return Booking.HoldType.STORED_VALUE, schedule.stored_value_cost_snapshot
    return Booking.HoldType.NONE, 0


def _available_balance(entitlement: MembershipEntitlement) -> int:
    held = Booking.objects.filter(
        student_id=entitlement.student_id,
        status=Booking.Status.BOOKED,
        hold_status=Booking.HoldStatus.HELD,
    ).aggregate(total=Sum("hold_value"))["total"] or 0
    return entitlement.balance - held


def _entitlement_snapshot(entitlement: MembershipEntitlement) -> dict:
    return {
        "kind": entitlement.kind,
        "starts_on": entitlement.starts_on.isoformat(),
        "expires_on": entitlement.expires_on.isoformat(),
        "balance": entitlement.balance,
    }


def _hold_snapshot(booking: Booking, *, before_status: str | None = None) -> dict:
    return {
        "type": None if booking.hold_type == Booking.HoldType.NONE else booking.hold_type,
        "value": booking.hold_value,
        "before_status": before_status,
        "after_status": booking.hold_status,
    }


def _attendance_snapshot(attendance: Attendance) -> dict:
    return {
        "status": attendance.status,
        "checked_in_at": attendance.checked_in_at.isoformat() if attendance.checked_in_at else None,
        "deduction_type": None if attendance.deduction_type == Booking.HoldType.NONE else attendance.deduction_type,
        "deduction_value": attendance.deduction_value,
        "deducted_at": attendance.deducted_at.isoformat() if attendance.deducted_at else None,
    }


def _validate_business_hours(store: Store, starts_at: datetime, ends_at: datetime) -> None:
    local_start = timezone.localtime(starts_at)
    local_end = timezone.localtime(ends_at)
    if local_start.date() != local_end.date():
        raise ConflictError(code="schedule_outside_business_hours", message="场次不能跨越自然日。")
    weekday = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[local_start.weekday()]
    if not any(
        datetime.strptime(slot["start"], "%H:%M").time() <= local_start.time()
        and local_end.time() <= datetime.strptime(slot["end"], "%H:%M").time()
        for slot in store.weekly_business_hours.get(weekday, [])
    ):
        raise ConflictError(code="schedule_outside_business_hours", message="场次必须完整位于门店营业时段内。")


@transaction.atomic
def create_schedule(
    *,
    actor_account_id: int,
    course_template_id: int,
    store_id: int,
    room_id: int,
    trainer_account_id: int,
    starts_at: datetime,
    ends_at: datetime,
    capacity: int | None = None,
    booking_deadline: datetime | None = None,
    publish: bool = False,
    creation_mode: str = CourseSchedule.CreationMode.SINGLE,
    recurring_batch_key: str = "",
    clock=timezone.now,
) -> CourseSchedule:
    _actor(actor_account_id)  # existence hint; authorization is repeated after locking
    template_hint = _one(
        CourseTemplate.objects.filter(id=course_template_id),
        resource="course_template",
        object_id=course_template_id,
    )
    company = _one(
        Company.objects.select_for_update().filter(id=template_hint.company_id),
        resource="company",
        object_id=template_hint.company_id,
    )
    store = _one(Store.objects.select_for_update().filter(id=store_id), resource="store", object_id=store_id)
    locked_accounts = {
        item.id: item
        for item in UserAccount.objects.select_for_update()
        .filter(id__in=sorted({actor_account_id, trainer_account_id}))
        .order_by("id")
    }
    actor = locked_accounts.get(actor_account_id)
    trainer = locked_accounts.get(trainer_account_id)
    if actor is None:
        raise NotFoundError(details={"resource": "account", "id": actor_account_id})
    if trainer is None:
        raise NotFoundError(details={"resource": "account", "id": trainer_account_id})
    _require_active_actor(actor)
    room = _one(Room.objects.select_for_update().filter(id=room_id), resource="room", object_id=room_id)
    template = CourseTemplate.objects.select_for_update().get(id=course_template_id)
    if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN:
        if actor.company_id != company.id:
            raise PermissionDenied()
        if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and actor.primary_store_id != store.id:
            raise PermissionDenied()
        if actor.platform_role not in [
            UserAccount.PlatformRole.COMPANY_ADMIN,
            UserAccount.PlatformRole.STORE_MANAGER,
        ]:
            raise PermissionDenied()
    elif actor.company_id is not None:
        raise PermissionDenied()
    target_capacity = template.default_capacity if capacity is None else capacity
    if template.status != CourseTemplate.Status.ACTIVE or store.status != store.Status.ACTIVE or room.status != room.Status.ACTIVE:
        raise ConflictError(code="schedule_resource_disabled", message="课程模板、门店或教室已停用。")
    if trainer.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="trainer_disabled", message="训练师账号已停用。")
    if trainer.platform_role != UserAccount.PlatformRole.TRAINER or trainer.company_id != company.id:
        raise ConflictError(code="trainer_scope_invalid", message="授课训练师必须是同公司训练师。")
    if store.company_id != company.id or room.store_id != store.id:
        raise ConflictError(code="schedule_scope_invalid", message="门店、教室和课程模板必须属于同一公司。")
    now = clock()
    if starts_at < now:
        raise ConflictError(code="schedule_start_in_past", message="不能创建已经开始的场次。")
    local_date = timezone.localtime(starts_at).date()
    if company.status != company.Status.ACTIVE or not (company.contract_starts_on <= local_date <= company.contract_ends_on):
        raise ConflictError(code="company_contract_inactive", message="公司当前不可新增排课。")
    _validate_business_hours(store, starts_at, ends_at)
    if CourseSchedule.objects.filter(
        status__in=[CourseSchedule.Status.DRAFT, CourseSchedule.Status.PUBLISHED],
        starts_at__lt=ends_at,
        ends_at__gt=starts_at,
    ).filter(models.Q(room_id=room.id) | models.Q(trainer_id=trainer.id)).exists():
        raise ConflictError(code="schedule_time_conflict", message="教室或训练师在该时间段已被占用。")
    schedule = CourseSchedule(
        company=company,
        store=store,
        room=room,
        course_template=template,
        course_name_snapshot=template.name,
        category_snapshot=template.category,
        trainer=trainer,
        starts_at=starts_at,
        ends_at=ends_at,
        capacity=target_capacity,
        count_cost_snapshot=template.count_cost,
        stored_value_cost_snapshot=template.stored_value_cost,
        booking_deadline=booking_deadline,
        creation_mode=creation_mode,
        recurring_batch_key=recurring_batch_key,
        created_by=actor,
        status=CourseSchedule.Status.DRAFT,
    )
    schedule.full_clean()
    schedule.save()
    if publish:
        schedule.status = CourseSchedule.Status.PUBLISHED
        schedule.save(update_fields=["status", "updated_at"])
        CourseScheduleStatusChange.objects.create(
            company_id=schedule.company_id,
            schedule=schedule,
            kind=CourseScheduleStatusChange.Kind.PUBLISH,
            before_status=CourseSchedule.Status.DRAFT,
            after_status=CourseSchedule.Status.PUBLISHED,
            actor=actor,
        )
    return schedule


@transaction.atomic
def create_recurring_schedules(
    *,
    actor_account_id: int,
    course_template_id: int,
    store_id: int,
    room_id: int,
    trainer_account_id: int,
    start_date: date,
    weekdays: list[int],
    weeks: int,
    start_time: time,
    end_time: time,
    capacity: int | None = None,
    booking_deadline_minutes: int | None = None,
    publish: bool = False,
    clock=timezone.now,
) -> list[CourseSchedule]:
    if not 1 <= weeks <= 52:
        raise ValidationError(details={"field": "weeks", "code": "out_of_range"})
    normalized_weekdays = sorted(set(weekdays))
    if normalized_weekdays != weekdays or not normalized_weekdays or any(day < 1 or day > 7 for day in normalized_weekdays):
        raise ValidationError(
            details={"field": "weekdays", "code": "invalid_weekdays", "message": "周几必须使用去重升序的 1–7。"}
        )
    if end_time <= start_time:
        raise ValidationError(details={"field": "end_time", "code": "invalid_time_range"})
    first_monday = start_date - timedelta(days=start_date.weekday())
    candidate_dates = [
        first_monday + timedelta(weeks=week_index, days=weekday - 1)
        for week_index in range(weeks)
        for weekday in normalized_weekdays
        if first_monday + timedelta(weeks=week_index, days=weekday - 1) >= start_date
    ]
    if len(candidate_dates) > 366:
        raise ValidationError(details={"field": "weekdays", "code": "too_many_candidates"})
    if not candidate_dates:
        raise ValidationError(details={"field": "weekdays", "code": "no_candidates"})
    batch_key = uuid4().hex
    created: list[CourseSchedule] = []
    tz = timezone.get_current_timezone()
    for candidate_date in candidate_dates:
        starts_at = timezone.make_aware(datetime.combine(candidate_date, start_time), tz)
        ends_at = timezone.make_aware(datetime.combine(candidate_date, end_time), tz)
        deadline = (
            starts_at - timedelta(minutes=booking_deadline_minutes)
            if booking_deadline_minutes is not None
            else None
        )
        created.append(create_schedule(
            actor_account_id=actor_account_id,
            course_template_id=course_template_id,
            store_id=store_id,
            room_id=room_id,
            trainer_account_id=trainer_account_id,
            starts_at=starts_at,
            ends_at=ends_at,
            capacity=capacity,
            booking_deadline=deadline,
            publish=publish,
            creation_mode=CourseSchedule.CreationMode.RECURRING,
            recurring_batch_key=batch_key,
            clock=clock,
        ))
    return created


@transaction.atomic
def publish_schedule(*, actor_account_id: int, schedule_id: int) -> CourseSchedule:
    actor = _actor(actor_account_id)
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule", object_id=schedule_id,
    )
    if not _can_administer_schedule(actor, schedule):
        raise PermissionDenied()
    if schedule.status == CourseSchedule.Status.PUBLISHED:
        return schedule
    if schedule.status != CourseSchedule.Status.DRAFT:
        raise ConflictError(code="schedule_not_publishable", message="只有草稿场次可以发布。")
    schedule.status = CourseSchedule.Status.PUBLISHED
    schedule.save(update_fields=["status", "updated_at"])
    CourseScheduleStatusChange.objects.create(
        company_id=schedule.company_id, schedule=schedule,
        kind=CourseScheduleStatusChange.Kind.PUBLISH,
        before_status=CourseSchedule.Status.DRAFT,
        after_status=CourseSchedule.Status.PUBLISHED,
        actor=actor,
    )
    return schedule


@transaction.atomic
def update_schedule(
    *, actor_account_id: int, schedule_id: int, values: dict, clock=timezone.now,
) -> CourseSchedule:
    actor_hint = _actor(actor_account_id)
    schedule_hint = _one(
        CourseSchedule.objects.filter(id=schedule_id),
        resource="course_schedule", object_id=schedule_id,
    )
    if not _can_administer_schedule(actor_hint, schedule_hint):
        raise PermissionDenied()
    allowed = {"store_id", "room_id", "trainer_account_id", "starts_at", "ends_at", "capacity", "booking_deadline"}
    unknown = set(values) - allowed
    if unknown:
        raise ValidationError(details={"fields": {field: [{"code": "unknown_field"}] for field in sorted(unknown)}})
    company = Company.objects.select_for_update().get(id=schedule_hint.company_id)
    store_ids = sorted({schedule_hint.store_id, values.get("store_id", schedule_hint.store_id)})
    stores = {item.id: item for item in Store.objects.select_for_update().filter(id__in=store_ids).order_by("id")}
    trainer_ids = sorted({schedule_hint.trainer_id, values.get("trainer_account_id", schedule_hint.trainer_id)})
    account_ids = sorted({actor_account_id, *trainer_ids})
    locked_accounts = {
        item.id: item
        for item in UserAccount.objects.select_for_update().filter(id__in=account_ids).order_by("id")
    }
    actor = locked_accounts.get(actor_account_id)
    if actor is None:
        raise NotFoundError(details={"resource": "account", "id": actor_account_id})
    _require_active_actor(actor)
    trainers = {account_id: locked_accounts[account_id] for account_id in trainer_ids if account_id in locked_accounts}
    room_ids = sorted({schedule_hint.room_id, values.get("room_id", schedule_hint.room_id)})
    rooms = {item.id: item for item in Room.objects.select_for_update().filter(id__in=room_ids).order_by("id")}
    CourseTemplate.objects.select_for_update().get(id=schedule_hint.course_template_id)
    schedule = CourseSchedule.objects.select_for_update().get(id=schedule_id)
    if (
        schedule.store_id != schedule_hint.store_id
        or schedule.room_id != schedule_hint.room_id
        or schedule.trainer_id != schedule_hint.trainer_id
        or schedule.course_template_id != schedule_hint.course_template_id
    ):
        raise ConflictError(
            code="schedule_changed_concurrently",
            message="场次资源已被其他操作修改，请刷新后重试。",
        )
    if not _can_administer_schedule(actor, schedule):
        raise PermissionDenied()
    if schedule.status in [CourseSchedule.Status.CANCELLED, CourseSchedule.Status.COMPLETED] or clock() >= schedule.starts_at:
        raise ConflictError(code="schedule_not_editable", message="已开始、已取消或已完成场次不能修改。")
    store_id = values.get("store_id", schedule.store_id)
    room_id = values.get("room_id", schedule.room_id)
    trainer_id = values.get("trainer_account_id", schedule.trainer_id)
    if store_id not in stores or room_id not in rooms or trainer_id not in trainers:
        raise NotFoundError(details={"resource": "schedule_dependency"})
    store, room, trainer = stores[store_id], rooms[room_id], trainers[trainer_id]
    starts_at = values.get("starts_at", schedule.starts_at)
    ends_at = values.get("ends_at", schedule.ends_at)
    capacity = values.get("capacity", schedule.capacity)
    booking_deadline = values.get("booking_deadline", schedule.booking_deadline)
    schedule_date = timezone.localtime(starts_at).date()
    if starts_at < clock() or not (company.contract_starts_on <= schedule_date <= company.contract_ends_on):
        raise ConflictError(code="company_contract_inactive", message="修改后的场次不在有效合同期或已经开始。")
    if store.company_id != schedule.company_id or room.store_id != store.id:
        raise ConflictError(code="schedule_scope_invalid", message="门店和教室必须属于场次公司。")
    if trainer.platform_role != UserAccount.PlatformRole.TRAINER or trainer.company_id != schedule.company_id or trainer.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="trainer_scope_invalid", message="授课训练师必须是同公司正常训练师。")
    if store.status != Store.Status.ACTIVE or room.status != Room.Status.ACTIVE:
        raise ConflictError(code="schedule_resource_disabled", message="门店或教室已停用。")
    _validate_business_hours(store, starts_at, ends_at)
    if CourseSchedule.objects.exclude(id=schedule.id).filter(
        status__in=[CourseSchedule.Status.DRAFT, CourseSchedule.Status.PUBLISHED],
        starts_at__lt=ends_at, ends_at__gt=starts_at,
    ).filter(models.Q(room_id=room.id) | models.Q(trainer_id=trainer.id)).exists():
        raise ConflictError(code="schedule_time_conflict", message="教室或训练师在该时间段已被占用。")
    booking_hints = list(Booking.objects.filter(schedule=schedule, status=Booking.Status.BOOKED).order_by("id"))
    student_ids = [booking.student_id for booking in booking_hints]
    students = {
        student.id: student for student in StudentProfile.objects.select_for_update().filter(id__in=student_ids).order_by("id")
    }
    entitlements = {
        item.student_id: item for item in MembershipEntitlement.objects.select_for_update().filter(student_id__in=student_ids).order_by("id")
    }
    active_bookings = list(
        Booking.objects.select_for_update().filter(id__in=[item.id for item in booking_hints]).order_by("id")
    )
    if capacity < len(active_bookings):
        raise ConflictError(code="capacity_below_bookings", message="容量不能低于当前有效预约数。")
    if active_bookings and any(key in values for key in ["store_id", "room_id", "trainer_account_id", "starts_at", "ends_at"]):
        for booking in active_bookings:
            student = students[booking.student_id]
            entitlement = entitlements[booking.student_id]
            if student.company_id != schedule.company_id or entitlement.starts_on > schedule_date or entitlement.expires_on < schedule_date:
                raise ConflictError(code="booking_invalid_after_schedule_change", message="修改后有学员不再满足会员或租户条件。")
            if Booking.objects.filter(
                student_id=student.id, status=Booking.Status.BOOKED,
                schedule__status=CourseSchedule.Status.PUBLISHED,
                schedule__starts_at__lt=ends_at, schedule__ends_at__gt=starts_at,
            ).exclude(schedule_id=schedule.id).exists():
                raise ConflictError(code="booking_invalid_after_schedule_change", message="修改后有学员产生时间冲突。")
    schedule.store = store
    schedule.room = room
    schedule.trainer = trainer
    schedule.starts_at = starts_at
    schedule.ends_at = ends_at
    schedule.capacity = capacity
    schedule.booking_deadline = booking_deadline
    schedule.full_clean()
    schedule.save(update_fields=[
        "store", "room", "trainer", "starts_at", "ends_at", "capacity", "booking_deadline", "updated_at",
    ])
    return schedule


@transaction.atomic
def create_booking(
    *,
    actor_account_id: int,
    schedule_id: int,
    student_id: int,
    clock=timezone.now,
) -> Booking:
    actor = _actor(actor_account_id)
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule",
        object_id=schedule_id,
    )
    company = _one(
        Company.objects.filter(id=schedule.company_id),
        resource="company",
        object_id=schedule.company_id,
    )
    student = _one(
        StudentProfile.objects.select_for_update().filter(id=student_id),
        resource="student_profile",
        object_id=student_id,
    )
    entitlement = _one(
        MembershipEntitlement.objects.select_for_update().filter(student_id=student.id),
        resource="membership_entitlement",
        object_id=student.id,
    )
    existing = Booking.objects.select_for_update().filter(
        schedule_id=schedule.id,
        student_id=student.id,
    ).first()
    now = clock()

    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        if student.account_id != actor.id:
            raise PermissionDenied()
    elif actor.platform_role == UserAccount.PlatformRole.TRAINER:
        if actor.company_id != student.company_id or student.primary_trainer_id != actor.id:
            raise PermissionDenied()
    elif not _can_administer_schedule(actor, schedule):
        raise PermissionDenied()
    if schedule.company_id != student.company_id or entitlement.company_id != student.company_id:
        raise PermissionDenied()
    schedule_date = timezone.localtime(schedule.starts_at).date()
    if company.status != Company.Status.ACTIVE or not (
        company.contract_starts_on <= schedule_date <= company.contract_ends_on
    ):
        raise ConflictError(code="company_contract_inactive", message="公司当前不可新增预约。")
    if schedule.status != CourseSchedule.Status.PUBLISHED or now >= schedule.starts_at:
        raise ConflictError(code="schedule_not_bookable", message="该场次当前不可预约。")
    if schedule.booking_deadline and now > schedule.booking_deadline:
        raise ConflictError(code="booking_deadline_passed", message="已超过预约截止时间。")
    if student.account.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="student_account_disabled", message="学员账号已停用。")
    if student.status != StudentProfile.Status.ACTIVE:
        raise ConflictError(code="student_disabled", message="学员档案已停用。")
    if entitlement.starts_on > schedule_date or entitlement.expires_on < schedule_date:
        raise ConflictError(code="membership_not_valid", message="会员权益在场次日期无效。")

    active_count = Booking.objects.filter(schedule_id=schedule.id, status=Booking.Status.BOOKED).count()
    if active_count >= schedule.capacity and (existing is None or existing.status != Booking.Status.BOOKED):
        raise ConflictError(code="schedule_full", message="场次已满。")
    conflict_exists = Booking.objects.filter(
        student_id=student.id,
        status=Booking.Status.BOOKED,
        schedule__status=CourseSchedule.Status.PUBLISHED,
        schedule__starts_at__lt=schedule.ends_at,
        schedule__ends_at__gt=schedule.starts_at,
    ).exclude(schedule_id=schedule.id).exists()
    if conflict_exists:
        raise ConflictError(code="student_time_conflict", message="学员在该时间段已有预约。")

    hold_type, hold_value = _hold_for(schedule, entitlement)
    if hold_value > _available_balance(entitlement):
        raise ConflictError(code="membership_balance_insufficient", message="会员可用余额不足。")
    hold_status = Booking.HoldStatus.NONE if hold_type == Booking.HoldType.NONE else Booking.HoldStatus.HELD
    if existing is not None:
        if existing.status == Booking.Status.BOOKED:
            raise ConflictError(code="booking_already_exists", message="学员已经预约该场次。")
        existing.status = Booking.Status.BOOKED
        existing.hold_type = hold_type
        existing.hold_value = hold_value
        existing.hold_status = hold_status
        existing.booked_at = now
        existing.cancelled_at = None
        existing.cancelled_by = None
        existing.cancellation_reason = ""
        existing.booked_by = actor
        existing.save(update_fields=[
            "status", "hold_type", "hold_value", "hold_status", "booked_at", "cancelled_at",
            "cancelled_by", "cancellation_reason", "booked_by", "updated_at",
        ])
        BookingStatusChange.objects.create(
            company_id=existing.company_id, booking=existing,
            kind=BookingStatusChange.Kind.RESTORE,
            before_status=Booking.Status.CANCELLED, after_status=Booking.Status.BOOKED,
            hold_change=_hold_snapshot(existing, before_status=Booking.HoldStatus.RELEASED),
            actor=actor,
        )
        return existing
    try:
        booking = Booking.objects.create(
            company_id=schedule.company_id,
            schedule=schedule,
            student=student,
            booked_by=actor,
            hold_type=hold_type,
            hold_value=hold_value,
            hold_status=hold_status,
        )
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"scheduling_booking_schedule_student_uniq"},
            sqlite_messages={"UNIQUE constraint failed: scheduling_booking.schedule_id, scheduling_booking.student_id"},
        ):
            raise
        raise ConflictError(code="booking_already_exists", message="学员已经预约该场次。") from exc
    BookingStatusChange.objects.create(
        company_id=booking.company_id, booking=booking,
        kind=BookingStatusChange.Kind.CREATE,
        before_status=None, after_status=Booking.Status.BOOKED,
        hold_change=_hold_snapshot(booking, before_status=None),
        actor=actor,
    )
    return booking


@transaction.atomic
def cancel_booking(
    *,
    actor_account_id: int,
    booking_id: int,
    cancellation_reason: str = "",
    clock=timezone.now,
) -> Booking:
    actor = _actor(actor_account_id)
    booking_hint = _one(
        Booking.objects.select_related("schedule", "student").filter(id=booking_id),
        resource="booking",
        object_id=booking_id,
    )
    CourseSchedule.objects.select_for_update().get(id=booking_hint.schedule_id)
    StudentProfile.objects.select_for_update().get(id=booking_hint.student_id)
    MembershipEntitlement.objects.select_for_update().filter(student_id=booking_hint.student_id).first()
    booking = Booking.objects.select_for_update().select_related("schedule", "student").get(id=booking_id)
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        if booking.student.account_id != actor.id:
            raise PermissionDenied()
    elif not _can_administer_schedule(actor, booking.schedule):
        raise PermissionDenied()
    if booking.status == Booking.Status.CANCELLED:
        return booking
    if Attendance.objects.filter(booking_id=booking.id).exists():
        raise ConflictError(code="booking_has_attendance", message="已有签到记录的预约不能取消。")
    now = clock()
    if now >= booking.schedule.starts_at:
        raise ConflictError(code="booking_not_cancellable", message="课程开始后不能取消预约。")
    before_hold_status = booking.hold_status
    booking.status = Booking.Status.CANCELLED
    if booking.hold_status == Booking.HoldStatus.HELD:
        booking.hold_status = Booking.HoldStatus.RELEASED
    booking.cancelled_at = now
    booking.cancelled_by = actor
    booking.cancellation_reason = cancellation_reason
    booking.save(update_fields=[
        "status", "hold_status", "cancelled_at", "cancelled_by", "cancellation_reason", "updated_at",
    ])
    BookingStatusChange.objects.create(
        company_id=booking.company_id, booking=booking,
        kind=BookingStatusChange.Kind.CANCEL,
        before_status=Booking.Status.BOOKED, after_status=Booking.Status.CANCELLED,
        hold_change=_hold_snapshot(booking, before_status=before_hold_status),
        reason=cancellation_reason, actor=actor,
    )
    return booking


@transaction.atomic
def cancel_schedule(
    *,
    actor_account_id: int,
    schedule_id: int,
    cancellation_reason: str = "",
    clock=timezone.now,
) -> CourseSchedule:
    actor = _actor(actor_account_id)
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule",
        object_id=schedule_id,
    )
    if not _can_administer_schedule(actor, schedule):
        raise PermissionDenied()
    if schedule.status == CourseSchedule.Status.CANCELLED:
        return schedule
    if schedule.status not in [CourseSchedule.Status.DRAFT, CourseSchedule.Status.PUBLISHED]:
        raise ConflictError(code="schedule_not_cancellable", message="该场次不能取消。")
    cancellation_reason = cancellation_reason.strip()
    if not cancellation_reason:
        raise ValidationError(details={"field": "cancellation_reason", "code": "required"})
    now = clock()
    if now >= schedule.starts_at:
        raise ConflictError(code="schedule_not_cancellable", message="已经开始的场次不能取消。")
    booking_hints = list(
        Booking.objects.filter(
            schedule_id=schedule.id,
            status=Booking.Status.BOOKED,
        ).order_by("id")
    )
    student_ids = sorted({booking.student_id for booking in booking_hints})
    list(StudentProfile.objects.select_for_update().filter(id__in=student_ids).order_by("id"))
    list(MembershipEntitlement.objects.select_for_update().filter(student_id__in=student_ids).order_by("id"))
    bookings = list(
        Booking.objects.select_for_update().filter(
            id__in=[booking.id for booking in booking_hints],
            status=Booking.Status.BOOKED,
        ).order_by("id")
    )
    if Attendance.objects.filter(
        booking_id__in=[booking.id for booking in bookings],
        status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
    ).exists():
        raise ConflictError(code="schedule_has_attendance", message="已有出勤签到的场次不能取消。")
    before_status = schedule.status
    schedule.status = CourseSchedule.Status.CANCELLED
    schedule.cancelled_at = now
    schedule.cancelled_by = actor
    schedule.cancellation_reason = cancellation_reason
    schedule.save(update_fields=[
        "status", "cancelled_at", "cancelled_by", "cancellation_reason", "updated_at",
    ])
    CourseScheduleStatusChange.objects.create(
        company_id=schedule.company_id, schedule=schedule,
        kind=CourseScheduleStatusChange.Kind.CANCEL,
        before_status=before_status, after_status=CourseSchedule.Status.CANCELLED,
        actor=actor, reason=cancellation_reason,
    )
    for booking in bookings:
        before_hold_status = booking.hold_status
        booking.status = Booking.Status.CANCELLED
        if booking.hold_status == Booking.HoldStatus.HELD:
            booking.hold_status = Booking.HoldStatus.RELEASED
        booking.cancelled_at = now
        booking.cancelled_by = actor
        booking.cancellation_reason = cancellation_reason
        booking.save(update_fields=[
            "status", "hold_status", "cancelled_at", "cancelled_by", "cancellation_reason", "updated_at",
        ])
        BookingStatusChange.objects.create(
            company_id=booking.company_id, booking=booking,
            kind=BookingStatusChange.Kind.SCHEDULE_CANCEL,
            before_status=Booking.Status.BOOKED, after_status=Booking.Status.CANCELLED,
            hold_change=_hold_snapshot(booking, before_status=before_hold_status),
            reason=cancellation_reason, actor=actor,
        )
    return schedule


@transaction.atomic
def record_attendance(
    *,
    actor_account_id: int,
    booking_id: int,
    status: str,
    checked_in_at: datetime | None = None,
    clock=timezone.now,
) -> Attendance:
    actor = _actor(actor_account_id)
    booking_hint = _one(
        Booking.objects.select_related("schedule", "student").filter(id=booking_id),
        resource="booking",
        object_id=booking_id,
    )
    CourseSchedule.objects.select_for_update().get(id=booking_hint.schedule_id)
    StudentProfile.objects.select_for_update().get(id=booking_hint.student_id)
    entitlement = _one(
        MembershipEntitlement.objects.select_for_update().filter(student_id=booking_hint.student_id),
        resource="membership_entitlement", object_id=booking_hint.student_id,
    )
    booking = Booking.objects.select_for_update().select_related("schedule", "student").get(id=booking_id)
    if status not in Attendance.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    now = clock()
    student_self_checkin = (
        actor.platform_role == UserAccount.PlatformRole.STUDENT
        and booking.student.account_id == actor.id
    )
    if not _can_record_attendance(actor, booking.schedule):
        if not student_self_checkin:
            raise PermissionDenied()
        if not (
            booking.schedule.starts_at - timedelta(minutes=30)
            <= now
            < booking.schedule.ends_at
        ):
            raise ConflictError(code="self_checkin_window_closed", message="当前不在自助签到时间窗内。")
    elif now < booking.schedule.starts_at:
        raise ConflictError(code="manual_attendance_too_early", message="人工登记考勤不能早于开课时间。")
    if booking.status != Booking.Status.BOOKED:
        raise ConflictError(code="booking_not_active", message="已取消预约不能签到。")
    if booking.schedule.status != CourseSchedule.Status.PUBLISHED:
        raise ConflictError(code="schedule_not_attendable", message="该场次当前不能登记签到。")
    if booking.student.account.status != UserAccount.Status.ACTIVE:
        raise ConflictError(code="student_account_disabled", message="学员账号已停用。")
    if booking.student.status != StudentProfile.Status.ACTIVE:
        raise ConflictError(code="student_disabled", message="学员档案已停用。")
    if student_self_checkin:
        status = (
            Attendance.Status.PRESENT
            if now <= booking.schedule.starts_at + timedelta(minutes=10)
            else Attendance.Status.LATE
        )
    existing_attendance = Attendance.objects.select_for_update().filter(booking_id=booking.id).first()
    if existing_attendance is not None:
        if existing_attendance.status == status:
            return existing_attendance
        raise ConflictError(code="attendance_requires_correction", message="变更已有签到必须提交更正原因。")
    present = status in [Attendance.Status.PRESENT, Attendance.Status.LATE]
    if student_self_checkin:
        checked_in_at = now
    elif present and checked_in_at is None:
        checked_in_at = now
    if not present:
        checked_in_at = None

    deduction_type = Booking.HoldType.NONE
    deduction_value = 0
    deducted_at = None
    if present and booking.hold_status == Booking.HoldStatus.HELD:
        if entitlement.balance < booking.hold_value:
            raise ConflictError(code="membership_balance_changed", message="会员余额不足，无法核销预占。")
        before_entitlement = _entitlement_snapshot(entitlement)
        entitlement.balance -= booking.hold_value
        entitlement.save(update_fields=["balance", "updated_at"])
        booking.hold_status = Booking.HoldStatus.CONSUMED
        deduction_type = booking.hold_type
        deduction_value = booking.hold_value
        deducted_at = now
        MembershipEntitlementChange.objects.create(
            company_id=entitlement.company_id,
            entitlement=entitlement,
            kind=MembershipEntitlementChange.Kind.ATTENDANCE_DEDUCTION,
            before_snapshot=before_entitlement,
            after_snapshot=_entitlement_snapshot(entitlement),
            reason=f"场次 {booking.schedule_id} 签到扣减",
            actor=actor,
        )
    elif not present and booking.hold_status == Booking.HoldStatus.HELD:
        booking.hold_status = Booking.HoldStatus.RELEASED
    booking.save(update_fields=["hold_status", "updated_at"])
    return Attendance.objects.create(
        booking=booking,
        company_id=booking.company_id,
        schedule_id=booking.schedule_id,
        student_id=booking.student_id,
        status=status,
        checked_in_at=checked_in_at,
        operated_by=actor,
        deduction_type=deduction_type,
        deduction_value=deduction_value,
        deducted_at=deducted_at,
    )


@transaction.atomic
def batch_record_attendance(
    *,
    actor_account_id: int,
    schedule_id: int,
    entries: list[dict],
    clock=timezone.now,
) -> list[Attendance]:
    actor = _actor(actor_account_id)
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule", object_id=schedule_id,
    )
    if not _can_record_attendance(actor, schedule):
        raise PermissionDenied()
    booking_ids = [entry.get("booking_id") for entry in entries]
    if not entries or any(not isinstance(value, int) for value in booking_ids) or len(booking_ids) != len(set(booking_ids)):
        raise ValidationError(details={"field": "entries", "code": "invalid_batch"})
    booking_hints = list(
        Booking.objects
        .filter(id__in=booking_ids, schedule_id=schedule.id)
        .order_by("id")
    )
    if len(booking_hints) != len(entries):
        raise ValidationError(details={"field": "entries", "code": "booking_scope_invalid"})
    student_ids = sorted({booking.student_id for booking in booking_hints})
    list(StudentProfile.objects.select_for_update().filter(id__in=student_ids).order_by("id"))
    list(MembershipEntitlement.objects.select_for_update().filter(student_id__in=student_ids).order_by("id"))
    list(Booking.objects.select_for_update().filter(id__in=booking_ids).order_by("id"))
    results = []
    for entry in entries:
        results.append(record_attendance(
            actor_account_id=actor_account_id,
            booking_id=entry["booking_id"],
            status=entry["status"],
            clock=clock,
        ))
    return results


@transaction.atomic
def correct_attendance(
    *,
    actor_account_id: int,
    attendance_id: int,
    status: str,
    reason: str,
    checked_in_at: datetime | None = None,
    clock=timezone.now,
) -> Attendance:
    actor = _actor(actor_account_id)
    attendance_hint = _one(
        Attendance.objects
        .select_related("schedule", "booking", "student")
        .filter(id=attendance_id),
        resource="attendance", object_id=attendance_id,
    )
    CourseSchedule.objects.select_for_update().get(id=attendance_hint.schedule_id)
    StudentProfile.objects.select_for_update().get(id=attendance_hint.student_id)
    entitlement = _one(
        MembershipEntitlement.objects.select_for_update().filter(student_id=attendance_hint.student_id),
        resource="membership_entitlement", object_id=attendance_hint.student_id,
    )
    booking = _one(
        Booking.objects.select_for_update().filter(id=attendance_hint.booking_id),
        resource="booking", object_id=attendance_hint.booking_id,
    )
    attendance = Attendance.objects.select_for_update().select_related(
        "schedule", "booking", "student"
    ).get(id=attendance_id)
    if not _can_record_attendance(actor, attendance.schedule):
        raise PermissionDenied()
    if status not in Attendance.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    reason = reason.strip()
    if not reason:
        raise ValidationError(details={"field": "reason", "code": "required"})
    if attendance.schedule.status == CourseSchedule.Status.CANCELLED:
        raise ConflictError(code="schedule_cancelled", message="已取消场次不能更正签到。")
    before = _attendance_snapshot(attendance)
    old_present = attendance.status in [Attendance.Status.PRESENT, Attendance.Status.LATE]
    new_present = status in [Attendance.Status.PRESENT, Attendance.Status.LATE]
    if old_present and not new_present:
        from apps.training.models import ClassRecord

        if ClassRecord.objects.filter(attendance_id=attendance.id).exists():
            raise ConflictError(
                code="attendance_has_class_record",
                message="已有课时档案的签到不能更正为缺席或请假。",
            )
    now = clock()

    if old_present and not new_present and attendance.deduction_value:
        before_entitlement = _entitlement_snapshot(entitlement)
        entitlement.balance += attendance.deduction_value
        entitlement.save(update_fields=["balance", "updated_at"])
        MembershipEntitlementChange.objects.create(
            company_id=entitlement.company_id, entitlement=entitlement,
            kind=MembershipEntitlementChange.Kind.ATTENDANCE_CORRECTION,
            before_snapshot=before_entitlement, after_snapshot=_entitlement_snapshot(entitlement),
            reason=reason, actor=actor,
        )
        booking.hold_status = Booking.HoldStatus.RELEASED
        attendance.deduction_type = Booking.HoldType.NONE
        attendance.deduction_value = 0
        attendance.deducted_at = None
    elif not old_present and new_present and booking.hold_type != Booking.HoldType.NONE:
        if entitlement.balance < booking.hold_value:
            raise ConflictError(code="membership_balance_insufficient", message="会员可用余额不足，不能更正为出勤。")
        before_entitlement = _entitlement_snapshot(entitlement)
        entitlement.balance -= booking.hold_value
        entitlement.save(update_fields=["balance", "updated_at"])
        MembershipEntitlementChange.objects.create(
            company_id=entitlement.company_id, entitlement=entitlement,
            kind=MembershipEntitlementChange.Kind.ATTENDANCE_CORRECTION,
            before_snapshot=before_entitlement, after_snapshot=_entitlement_snapshot(entitlement),
            reason=reason, actor=actor,
        )
        booking.hold_status = Booking.HoldStatus.CONSUMED
        attendance.deduction_type = booking.hold_type
        attendance.deduction_value = booking.hold_value
        attendance.deducted_at = now

    attendance.status = status
    attendance.checked_in_at = (checked_in_at or now) if new_present else None
    attendance.operated_by = actor
    booking.save(update_fields=["hold_status", "updated_at"])
    attendance.save(update_fields=[
        "status", "checked_in_at", "operated_by", "deduction_type",
        "deduction_value", "deducted_at", "updated_at",
    ])
    after = _attendance_snapshot(attendance)
    if after != before:
        AttendanceCorrection.objects.create(
            company_id=attendance.company_id, attendance=attendance,
            before_snapshot=before, after_snapshot=after,
            reason=reason, actor=actor,
        )
    return attendance


@transaction.atomic
def complete_schedule(
    *,
    schedule_id: int,
    actor_account_id: int | None = None,
    clock=timezone.now,
) -> CourseSchedule:
    actor = _actor(actor_account_id) if actor_account_id is not None else None
    schedule = _one(
        CourseSchedule.objects.select_for_update().filter(id=schedule_id),
        resource="course_schedule", object_id=schedule_id,
    )
    if actor is not None and not _can_administer_schedule(actor, schedule):
        raise PermissionDenied()
    if schedule.status == CourseSchedule.Status.COMPLETED:
        return schedule
    if schedule.status != CourseSchedule.Status.PUBLISHED:
        raise ConflictError(code="schedule_not_completable", message="只有已发布场次可以完成。")
    now = clock()
    if now < schedule.ends_at:
        raise ConflictError(code="schedule_not_ended", message="场次结束后才能完成。")
    booking_hints = list(Booking.objects.filter(schedule=schedule, status=Booking.Status.BOOKED).order_by("id"))
    student_ids = sorted({booking.student_id for booking in booking_hints})
    list(StudentProfile.objects.select_for_update().filter(id__in=student_ids).order_by("id"))
    list(MembershipEntitlement.objects.select_for_update().filter(student_id__in=student_ids).order_by("id"))
    bookings = list(
        Booking.objects.select_for_update().filter(id__in=[item.id for item in booking_hints]).order_by("id")
    )
    existing_booking_ids = set(
        Attendance.objects.select_for_update().filter(schedule=schedule).values_list("booking_id", flat=True)
    )
    operator_id = actor.id if actor is not None else schedule.trainer_id
    for booking in bookings:
        if booking.id not in existing_booking_ids:
            record_attendance(
                actor_account_id=operator_id,
                booking_id=booking.id,
                status=Attendance.Status.ABSENT,
                clock=lambda: now,
            )
    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = now
    schedule.save(update_fields=["status", "completed_at", "updated_at"])
    CourseScheduleStatusChange.objects.create(
        company_id=schedule.company_id, schedule=schedule,
        kind=CourseScheduleStatusChange.Kind.COMPLETE,
        before_status=CourseSchedule.Status.PUBLISHED,
        after_status=CourseSchedule.Status.COMPLETED,
        source=(CourseScheduleStatusChange.Source.USER if actor else CourseScheduleStatusChange.Source.SYSTEM),
        actor=actor,
    )
    return schedule
