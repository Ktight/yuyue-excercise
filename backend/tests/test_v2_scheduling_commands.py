from datetime import date, timedelta

import pytest
from django.utils import timezone

from application.commands.v2_scheduling import (
    cancel_booking,
    cancel_schedule,
    create_booking,
    create_schedule,
    record_attendance,
)
from application.errors import ConflictError, PermissionDenied
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import Attendance, Booking, CourseSchedule, CourseTemplate
from apps.venues.models import Company, Room, Store


pytestmark = pytest.mark.django_db


def v2_fixture(*, capacity=2, balance=2):
    today = timezone.localdate()
    company = Company.objects.create(
        name="V2 公司",
        contact_name="负责人",
        contact_mobile="13800000000",
        contract_starts_on=today - timedelta(days=1),
        contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    store = Store.objects.create(
        company=company, name="一店", address="地址",
        weekly_business_hours={
            key: [{"start": "00:00", "end": "23:59"}]
            for key in ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
        },
    )
    room = Room.objects.create(store=store, name="一教室", capacity=capacity)
    admin = UserAccount.objects.create_user(
        mobile="13810000000", password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )
    trainer = UserAccount.objects.create_user(
        mobile="13810000001", password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    student_account = UserAccount.objects.create_user(
        mobile="13810000002", password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    student = StudentProfile.objects.create(company=company, account=student_account, home_store=store)
    entitlement = MembershipEntitlement.objects.create(
        company=company, student=student, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=today, expires_on=today + timedelta(days=30), balance=balance,
    )
    template = CourseTemplate.objects.create(
        company=company, name="小班瑜伽", category=CourseTemplate.Category.SMALL_GROUP,
        default_duration_minutes=60, default_capacity=capacity,
        difficulty=CourseTemplate.Difficulty.BEGINNER, count_cost=1,
    )
    now = timezone.now()
    schedule = CourseSchedule.objects.create(
        company=company, store=store, room=room, course_template=template,
        course_name_snapshot=template.name, category_snapshot=template.category,
        trainer=trainer, starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3),
        capacity=capacity, count_cost_snapshot=1, status=CourseSchedule.Status.PUBLISHED,
    )
    return company, store, admin, trainer, student_account, student, entitlement, schedule


def test_booking_holds_entitlement_and_student_cancellation_does_not_cancel_schedule():
    _, _, _, _, student_account, student, entitlement, schedule = v2_fixture()
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    assert booking.hold_status == Booking.HoldStatus.HELD
    entitlement.refresh_from_db()
    assert entitlement.balance == 2

    cancel_booking(actor_account_id=student_account.id, booking_id=booking.id, cancellation_reason="临时有事")
    booking.refresh_from_db()
    schedule.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED
    assert booking.hold_status == Booking.HoldStatus.RELEASED
    assert schedule.status == CourseSchedule.Status.PUBLISHED


def test_rebooking_refreshes_the_booking_timestamp():
    _, _, _, _, student_account, student, _, schedule = v2_fixture()
    first_time = schedule.starts_at - timedelta(days=2)
    second_time = first_time + timedelta(hours=1)
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
        clock=lambda: first_time,
    )
    cancel_booking(
        actor_account_id=student_account.id,
        booking_id=booking.id,
        clock=lambda: first_time + timedelta(minutes=10),
    )

    rebooked = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
        clock=lambda: second_time,
    )

    assert rebooked.id == booking.id
    assert rebooked.booked_at == second_time


def test_schedule_cancellation_cancels_all_bookings_and_releases_holds():
    company, store, admin, _, first_account, first, _, schedule = v2_fixture()
    second_account = UserAccount.objects.create_user(
        mobile="13810000003", password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    second = StudentProfile.objects.create(company=company, account=second_account, home_store=store)
    MembershipEntitlement.objects.create(
        company=company, student=second, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=date.today(), expires_on=date.today() + timedelta(days=30), balance=2,
    )
    first_booking = create_booking(actor_account_id=first_account.id, schedule_id=schedule.id, student_id=first.id)
    second_booking = create_booking(actor_account_id=second_account.id, schedule_id=schedule.id, student_id=second.id)

    cancel_schedule(actor_account_id=admin.id, schedule_id=schedule.id, cancellation_reason="门店停课")
    schedule.refresh_from_db()
    first_booking.refresh_from_db()
    second_booking.refresh_from_db()
    assert schedule.status == CourseSchedule.Status.CANCELLED
    assert {first_booking.status, second_booking.status} == {Booking.Status.CANCELLED}
    assert {first_booking.hold_status, second_booking.hold_status} == {Booking.HoldStatus.RELEASED}


def test_attendance_consumes_hold_and_deducts_exactly_once():
    _, _, _, trainer, student_account, student, entitlement, schedule = v2_fixture()
    booking = create_booking(actor_account_id=student_account.id, schedule_id=schedule.id, student_id=student.id)
    attendance = record_attendance(
        actor_account_id=trainer.id,
        booking_id=booking.id,
        status=Attendance.Status.PRESENT,
        clock=lambda: schedule.starts_at,
    )
    booking.refresh_from_db()
    entitlement.refresh_from_db()
    assert attendance.deduction_value == 1
    assert booking.hold_status == Booking.HoldStatus.CONSUMED
    assert entitlement.balance == 1
    repeated = record_attendance(
        actor_account_id=trainer.id, booking_id=booking.id,
        status=Attendance.Status.PRESENT, clock=lambda: schedule.starts_at,
    )
    assert repeated.id == attendance.id


def test_trainer_can_only_book_for_a_responsible_student():
    _, _, _, trainer, _, student, _, schedule = v2_fixture()
    with pytest.raises(PermissionDenied):
        create_booking(actor_account_id=trainer.id, schedule_id=schedule.id, student_id=student.id)

    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer"])
    booking = create_booking(actor_account_id=trainer.id, schedule_id=schedule.id, student_id=student.id)
    assert booking.booked_by_id == trainer.id


def test_manager_cannot_book_or_check_in_a_disabled_student_account():
    _, _, admin, trainer, student_account, student, _, schedule = v2_fixture()
    student_account.status = UserAccount.Status.DISABLED
    student_account.save(update_fields=["status"])

    with pytest.raises(ConflictError) as exc:
        create_booking(
            actor_account_id=admin.id,
            schedule_id=schedule.id,
            student_id=student.id,
        )
    assert exc.value.code == "student_account_disabled"

    student_account.status = UserAccount.Status.ACTIVE
    student_account.save(update_fields=["status"])
    booking = create_booking(
        actor_account_id=admin.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    student_account.status = UserAccount.Status.DISABLED
    student_account.save(update_fields=["status"])

    with pytest.raises(ConflictError) as exc:
        record_attendance(
            actor_account_id=trainer.id,
            booking_id=booking.id,
            status=Attendance.Status.PRESENT,
            clock=lambda: schedule.starts_at,
        )
    assert exc.value.code == "student_account_disabled"


def test_trainer_cannot_cancel_a_student_booking_or_the_schedule():
    _, _, _, trainer, student_account, student, _, schedule = v2_fixture()
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )

    with pytest.raises(PermissionDenied):
        cancel_booking(actor_account_id=trainer.id, booking_id=booking.id)
    with pytest.raises(PermissionDenied):
        cancel_schedule(actor_account_id=trainer.id, schedule_id=schedule.id)


def test_student_self_check_in_is_present_only_and_within_the_check_in_window():
    _, _, _, _, student_account, student, _, schedule = v2_fixture()
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )

    attendance = record_attendance(
        actor_account_id=student_account.id,
        booking_id=booking.id,
        status=Attendance.Status.LATE,
        clock=lambda: schedule.starts_at - timedelta(minutes=15),
    )
    assert attendance.status == Attendance.Status.PRESENT
    with pytest.raises(ConflictError) as exc:
        record_attendance(
            actor_account_id=student_account.id,
            booking_id=booking.id,
            status=Attendance.Status.PRESENT,
            clock=lambda: schedule.starts_at - timedelta(minutes=31),
        )
    assert exc.value.code == "self_checkin_window_closed"


def test_booking_with_attendance_cannot_be_cancelled():
    _, _, _, trainer, student_account, student, entitlement, schedule = v2_fixture()
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    record_attendance(
        actor_account_id=trainer.id,
        booking_id=booking.id,
        status=Attendance.Status.PRESENT,
        clock=lambda: schedule.starts_at,
    )

    with pytest.raises(ConflictError) as exc:
        cancel_booking(actor_account_id=student_account.id, booking_id=booking.id)
    assert exc.value.code == "booking_has_attendance"
    booking.refresh_from_db()
    entitlement.refresh_from_db()
    assert booking.status == Booking.Status.BOOKED
    assert booking.hold_status == Booking.HoldStatus.CONSUMED
    assert entitlement.balance == 1


def test_schedule_with_present_attendance_cannot_be_cancelled():
    _, _, admin, trainer, student_account, student, _, schedule = v2_fixture()
    booking = create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    record_attendance(
        actor_account_id=trainer.id,
        booking_id=booking.id,
        status=Attendance.Status.PRESENT,
        clock=lambda: schedule.starts_at,
    )

    with pytest.raises(ConflictError) as exc:
        cancel_schedule(actor_account_id=admin.id, schedule_id=schedule.id, cancellation_reason="临时停课")
    assert exc.value.code == "schedule_has_attendance"
    schedule.refresh_from_db()
    booking.refresh_from_db()
    assert schedule.status == CourseSchedule.Status.PUBLISHED
    assert booking.status == Booking.Status.BOOKED


def test_zero_cost_count_course_is_rejected_as_invalid_snapshot():
    _, _, _, _, student_account, student, _, schedule = v2_fixture()
    schedule.count_cost_snapshot = 0
    schedule.save(update_fields=["count_cost_snapshot"])

    with pytest.raises(ConflictError) as exc:
        create_booking(
            actor_account_id=student_account.id,
            schedule_id=schedule.id,
            student_id=student.id,
        )

    assert exc.value.code == "invalid_schedule_cost_snapshot"


def test_cannot_create_a_schedule_in_the_past():
    _, store, admin, trainer, _, _, _, existing = v2_fixture()
    starts_at = timezone.now() - timedelta(hours=2)

    with pytest.raises(ConflictError) as exc:
        create_schedule(
            actor_account_id=admin.id,
            course_template_id=existing.course_template_id,
            store_id=store.id,
            room_id=existing.room_id,
            trainer_account_id=trainer.id,
            starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=1),
            publish=True,
        )
    assert exc.value.code == "schedule_start_in_past"
