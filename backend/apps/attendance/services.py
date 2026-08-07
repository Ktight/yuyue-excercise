from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.constants import AttendanceStatus
from core.constants import UserRole
from core.exceptions import ConflictError, ResourceNotFound
from core.tenant_integrity import assert_same_company

from .models import Attendance


FINAL_STATUSES = {
    AttendanceStatus.PRESENT,
    AttendanceStatus.LATE,
    AttendanceStatus.ABSENT,
    AttendanceStatus.LEAVE,
}


def ensure_attendance_for_booking(booking):
    """Create the pending workflow row together with an active booking."""
    return Attendance.objects.get_or_create(
        booking=booking,
        defaults={
            'company_id': booking.company_id,
            'schedule': booking.schedule,
            'student': booking.student,
            'status': AttendanceStatus.PENDING,
        },
    )[0]


def _schedule_start(schedule):
    starts_at = datetime.combine(schedule.course_date, schedule.start_time)
    return timezone.make_aware(starts_at, timezone.get_current_timezone())


def _schedule_end(schedule):
    ends_at = datetime.combine(schedule.course_date, schedule.end_time)
    return timezone.make_aware(ends_at, timezone.get_current_timezone())


@transaction.atomic
def student_check_in(attendance_id, student, *, company_id):
    """Record the student's own arrival without deciding final attendance."""
    queryset = (
        Attendance.objects.select_for_update()
        .select_related('schedule', 'booking')
        .filter(
            company_id=company_id,
            student=student,
            booking__status='booked',
        )
    )
    try:
        attendance = queryset.get(pk=attendance_id)
    except Attendance.DoesNotExist:
        raise ResourceNotFound(message='考勤记录不存在。') from None

    if attendance.status != AttendanceStatus.PENDING:
        raise ConflictError(
            code='ATTENDANCE_ALREADY_ACTIONED',
            message='该考勤记录已签到或已确认。',
        )

    checked_at = timezone.now()
    early_minutes = int(
        getattr(settings, 'ATTENDANCE_CHECK_IN_EARLY_MINUTES', 30)
    )
    opens_at = _schedule_start(attendance.schedule) - timedelta(
        minutes=early_minutes
    )
    closes_at = _schedule_end(attendance.schedule)
    if checked_at < opens_at:
        raise ConflictError(
            code='ATTENDANCE_CHECK_IN_NOT_OPEN',
            message='尚未到签到时间。',
        )
    if checked_at > closes_at:
        raise ConflictError(
            code='ATTENDANCE_CHECK_IN_CLOSED',
            message='签到时间已结束。',
        )

    attendance.check_in_time = checked_at
    attendance.status = AttendanceStatus.CHECKED_IN
    attendance.checked_by = student
    attendance.save(
        update_fields=['check_in_time', 'status', 'checked_by', 'updated_at']
    )
    return attendance


def _can_confirm(actor, attendance):
    if actor.role == UserRole.SUPER_ADMIN:
        return True
    if actor.company_id != attendance.company_id:
        return False
    if actor.role == UserRole.COMPANY_ADMIN:
        return True
    if actor.role == UserRole.STORE_MANAGER:
        return actor.store_id == attendance.schedule.store_id
    return (
        actor.role == UserRole.TRAINER
        and actor.id == attendance.schedule.trainer_id
    )


@transaction.atomic
def confirm_attendance(
    attendance_id,
    actor,
    *,
    company_id,
    final_status,
    note='',
):
    """Let the authorized trainer/staff confirm the final attendance fact."""
    try:
        attendance = (
            Attendance.objects.select_for_update()
            .select_related(
                'schedule',
                'schedule__store',
                'schedule__trainer',
                'schedule__room',
                'schedule__room__store',
                'student',
                'booking',
            )
            .get(pk=attendance_id, company_id=company_id)
        )
    except Attendance.DoesNotExist:
        raise ResourceNotFound(message='考勤记录不存在。') from None
    related = {
        'attendance': attendance,
        'schedule': attendance.schedule,
        'student': attendance.student,
        'booking': attendance.booking,
        'store': attendance.schedule.store,
        'trainer': attendance.schedule.trainer,
        'room': attendance.schedule.room,
    }
    if actor.company_id is not None:
        related['actor'] = actor
    assert_same_company(company_id, **related)
    if not _can_confirm(actor, attendance):
        raise ResourceNotFound(message='考勤记录不存在。')
    if final_status not in FINAL_STATUSES:
        raise ValueError('final_status must be a confirmed attendance status.')
    if attendance.status in FINAL_STATUSES:
        raise ConflictError(
            code='ATTENDANCE_ALREADY_CONFIRMED',
            message='该考勤记录已经确认。',
        )
    if (
        final_status in {AttendanceStatus.PRESENT, AttendanceStatus.LATE}
        and attendance.status != AttendanceStatus.CHECKED_IN
    ):
        raise ConflictError(
            code='ATTENDANCE_STUDENT_CHECK_IN_REQUIRED',
            message='学员尚未主动签到，不能确认到课或迟到。',
        )

    attendance.status = final_status
    attendance.confirmed_at = timezone.now()
    attendance.confirmed_by = actor
    attendance.confirmation_note = note.strip()
    attendance.save(
        update_fields=[
            'status',
            'confirmed_at',
            'confirmed_by',
            'confirmation_note',
            'updated_at',
        ]
    )
    return attendance


def get_student_attendance_stats(attendances, student_id):
    """Return attendance rate and current attendance streak for one student."""
    records = list(
        attendances.filter(
            student_id=student_id,
            status__in=FINAL_STATUSES,
        )
        .select_related('schedule')
        .order_by('-schedule__course_date', '-schedule__start_time', '-id')
    )
    attended_statuses = {AttendanceStatus.PRESENT, AttendanceStatus.LATE}
    attended_count = sum(
        attendance.status in attended_statuses for attendance in records
    )
    late_count = sum(
        attendance.status == AttendanceStatus.LATE for attendance in records
    )
    leave_count = sum(
        attendance.status == AttendanceStatus.LEAVE for attendance in records
    )
    consecutive_attendance = 0
    for attendance in records:
        if attendance.status not in attended_statuses:
            break
        consecutive_attendance += 1

    total_count = len(records)
    attendance_rate = (
        round(attended_count * 100 / total_count, 2) if total_count else 0.0
    )
    return {
        'student_id': student_id,
        'total_count': total_count,
        'attended_count': attended_count,
        'attendance_rate': attendance_rate,
        'late_count': late_count,
        'leave_count': leave_count,
        'consecutive_attendance': consecutive_attendance,
    }


def get_schedule_attendance_stats(schedule, attendances):
    """Return booking, arrival and attendance-rate totals for one schedule."""
    booking_count = schedule.bookings.filter(status='booked').count()
    arrived_count = attendances.filter(
        schedule=schedule,
        booking__status='booked',
        status__in=[AttendanceStatus.PRESENT, AttendanceStatus.LATE],
    ).count()
    attendance_rate = (
        round(arrived_count * 100 / booking_count, 2) if booking_count else 0.0
    )
    return {
        'schedule_id': schedule.id,
        'booking_count': booking_count,
        'arrived_count': arrived_count,
        'attendance_rate': attendance_rate,
    }
