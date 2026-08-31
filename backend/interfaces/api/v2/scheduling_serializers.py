from rest_framework import serializers

from .pagination import PaginatedListSerializer
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord


class RecurrenceSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    weekdays = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=7), min_length=1)
    weeks = serializers.IntegerField(min_value=1, max_value=52)
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    booking_deadline_minutes = serializers.IntegerField(min_value=0, required=False, allow_null=True)


class ScheduleWriteSerializer(serializers.Serializer):
    course_template_id = serializers.IntegerField(min_value=1)
    store_id = serializers.IntegerField(min_value=1)
    room_id = serializers.IntegerField(min_value=1)
    trainer_id = serializers.IntegerField(min_value=1)
    starts_at = serializers.DateTimeField(required=False)
    ends_at = serializers.DateTimeField(required=False)
    capacity = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    booking_deadline = serializers.DateTimeField(required=False, allow_null=True)
    publish = serializers.BooleanField(default=False)
    mode = serializers.ChoiceField(choices=CourseSchedule.CreationMode.choices, default=CourseSchedule.CreationMode.SINGLE)
    recurrence = RecurrenceSerializer(required=False)

    def validate(self, attrs):
        mode = attrs.get("mode", CourseSchedule.CreationMode.SINGLE)
        if mode == CourseSchedule.CreationMode.SINGLE:
            if "starts_at" not in attrs or "ends_at" not in attrs:
                raise serializers.ValidationError("单次排课必须提供 starts_at 和 ends_at。")
            if "recurrence" in attrs:
                raise serializers.ValidationError("单次排课不能提供 recurrence。")
        elif "recurrence" not in attrs:
            raise serializers.ValidationError("周期排课必须提供 recurrence。")
        return attrs


class ScheduleUpdateSerializer(serializers.Serializer):
    store_id = serializers.IntegerField(min_value=1, required=False)
    room_id = serializers.IntegerField(min_value=1, required=False)
    trainer_id = serializers.IntegerField(min_value=1, required=False)
    starts_at = serializers.DateTimeField(required=False)
    ends_at = serializers.DateTimeField(required=False)
    capacity = serializers.IntegerField(min_value=1, required=False)
    booking_deadline = serializers.DateTimeField(required=False, allow_null=True)


class ScheduleCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False, trim_whitespace=True)


class BookingCreateSerializer(serializers.Serializer):
    schedule_id = serializers.IntegerField(min_value=1)
    student_id = serializers.IntegerField(min_value=1, required=False)


class BookingCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True, required=False, default="")


class AttendanceCreateSerializer(serializers.Serializer):
    booking_id = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=Attendance.Status.choices, default=Attendance.Status.PRESENT)


class AttendanceBatchEntrySerializer(serializers.Serializer):
    booking_id = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=Attendance.Status.choices)


class AttendanceBatchSerializer(serializers.Serializer):
    entries = AttendanceBatchEntrySerializer(many=True, allow_empty=False)


class AttendanceCorrectionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Attendance.Status.choices)
    reason = serializers.CharField(allow_blank=False, trim_whitespace=True)
    checked_in_at = serializers.DateTimeField(required=False, allow_null=True)


class ScheduleSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    store_id = serializers.CharField()
    store_name = serializers.CharField()
    room_id = serializers.CharField()
    room_name = serializers.CharField()
    course_template_id = serializers.CharField()
    course_name = serializers.CharField()
    category = serializers.CharField()
    trainer_id = serializers.CharField()
    trainer_name = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    capacity = serializers.IntegerField()
    bookings_count = serializers.IntegerField()
    booking_deadline = serializers.DateTimeField(allow_null=True)
    mode = serializers.CharField()
    recurring_batch_key = serializers.CharField()
    status = serializers.CharField()
    completed_at = serializers.DateTimeField(allow_null=True)
    cancelled_at = serializers.DateTimeField(allow_null=True)
    cancellation_reason = serializers.CharField()
    course_description = serializers.CharField()
    course_cover = serializers.CharField()
    course_difficulty = serializers.CharField()
    trainer_avatar = serializers.CharField()
    viewer_booking_id = serializers.CharField(allow_null=True)
    viewer_booking_status = serializers.CharField(allow_null=True)
    booking_availability = serializers.ChoiceField(
        choices=["open", "already_booked", "full", "deadline_passed", "started", "not_published"],
    )
    can_book = serializers.BooleanField()


class ScheduleListSerializer(PaginatedListSerializer):
    results = ScheduleSerializer(many=True)


class RecurringScheduleResultSerializer(serializers.Serializer):
    created_count = serializers.IntegerField()
    results = ScheduleSerializer(many=True)


class StudentBriefSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    home_store_id = serializers.CharField()


class AttendanceSerializer(serializers.Serializer):
    id = serializers.CharField()
    booking_id = serializers.CharField()
    schedule_id = serializers.CharField()
    student_id = serializers.CharField()
    student_name = serializers.CharField()
    status = serializers.CharField()
    checked_in_at = serializers.DateTimeField(allow_null=True)
    operated_by_id = serializers.CharField()
    deduction_type = serializers.CharField(allow_null=True)
    deduction_value = serializers.IntegerField()
    deducted_at = serializers.DateTimeField(allow_null=True)


class BookingAttendanceSerializer(AttendanceSerializer):
    class_record_id = serializers.CharField(allow_null=True)
    feedback_id = serializers.CharField(allow_null=True)


class BookingSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    status = serializers.CharField()
    booked_at = serializers.DateTimeField()
    student = StudentBriefSerializer()
    schedule = ScheduleSerializer()
    hold_type = serializers.CharField(allow_null=True)
    hold_value = serializers.IntegerField()
    hold_status = serializers.CharField()
    cancelled_at = serializers.DateTimeField(allow_null=True)
    cancellation_reason = serializers.CharField()
    attendance = BookingAttendanceSerializer(allow_null=True)


class BookingListSerializer(PaginatedListSerializer):
    results = BookingSerializer(many=True)


class AttendanceListSerializer(PaginatedListSerializer):
    results = AttendanceSerializer(many=True)


class AttendanceStatsSerializer(serializers.Serializer):
    students = serializers.ListField(child=serializers.DictField())
    schedules = serializers.ListField(child=serializers.DictField())


def _booking_availability(schedule: CourseSchedule, viewer_booking, now, booked_count=None) -> str:
    if schedule.status != CourseSchedule.Status.PUBLISHED:
        return "not_published"
    if now >= schedule.starts_at:
        return "started"
    if viewer_booking is not None and viewer_booking.status == "booked":
        return "already_booked"
    if schedule.booking_deadline is not None and now > schedule.booking_deadline:
        return "deadline_passed"
    booked_count = booked_count if booked_count is not None else getattr(schedule, "bookings_count", None)
    if booked_count is None:
        booked_count = schedule.bookings.filter(status="booked").count()
    if booked_count >= schedule.capacity:
        return "full"
    return "open"


def serialize_schedule(
    schedule: CourseSchedule,
    *,
    viewer_booking=None,
    now=None,
    bookings_count=None,
) -> dict:
    if viewer_booking is None:
        viewer_bookings = getattr(schedule, "viewer_bookings", ())
        viewer_booking = viewer_bookings[0] if viewer_bookings else None
    now = now or timezone.now()
    availability = _booking_availability(schedule, viewer_booking, now, bookings_count)
    if bookings_count is None:
        bookings_count = getattr(schedule, "bookings_count", None)
    if bookings_count is None:
        bookings_count = schedule.bookings.filter(status="booked").count()
    return {
        "id": str(schedule.id),
        "company_id": str(schedule.company_id),
        "store_id": str(schedule.store_id),
        "store_name": schedule.store.name,
        "room_id": str(schedule.room_id),
        "room_name": schedule.room.name,
        "course_template_id": str(schedule.course_template_id),
        "course_name": schedule.course_name_snapshot,
        "category": schedule.category_snapshot,
        "trainer_id": str(schedule.trainer_id),
        "trainer_name": schedule.trainer.name,
        "starts_at": schedule.starts_at.isoformat(),
        "ends_at": schedule.ends_at.isoformat(),
        "capacity": schedule.capacity,
        "bookings_count": bookings_count,
        "booking_deadline": schedule.booking_deadline.isoformat() if schedule.booking_deadline else None,
        "mode": schedule.creation_mode,
        "recurring_batch_key": schedule.recurring_batch_key,
        "status": schedule.status,
        "completed_at": schedule.completed_at.isoformat() if schedule.completed_at else None,
        "cancelled_at": schedule.cancelled_at.isoformat() if schedule.cancelled_at else None,
        "cancellation_reason": schedule.cancellation_reason,
        "course_description": schedule.course_template.description,
        "course_cover": schedule.course_template.cover,
        "course_difficulty": schedule.course_template.difficulty,
        "trainer_avatar": schedule.trainer.avatar,
        "viewer_booking_id": str(viewer_booking.id) if viewer_booking is not None else None,
        "viewer_booking_status": viewer_booking.status if viewer_booking is not None else None,
        "booking_availability": availability,
        "can_book": availability == "open",
    }


def serialize_booking(booking) -> dict:
    try:
        attendance = booking.attendance
    except ObjectDoesNotExist:
        attendance = None
    attendance_payload = None
    if attendance is not None:
        try:
            class_record = attendance.class_record
        except ObjectDoesNotExist:
            class_record = None
        completed_record = (
            class_record
            if class_record is not None and class_record.status == ClassRecord.Status.COMPLETED
            else None
        )
        feedback_id = None
        if completed_record is not None:
            try:
                feedback_id = completed_record.feedback.id
            except ObjectDoesNotExist:
                pass
        attendance_payload = {
            **serialize_attendance(attendance),
            "class_record_id": str(completed_record.id) if completed_record is not None else None,
            "feedback_id": str(feedback_id) if feedback_id is not None else None,
        }
    return {
        "id": str(booking.id),
        "company_id": str(booking.company_id),
        "status": booking.status,
        "booked_at": booking.booked_at.isoformat(),
        "student": {
            "id": str(booking.student_id),
            "name": booking.student.account.name,
            "home_store_id": str(booking.student.home_store_id),
        },
        "schedule": serialize_schedule(
            booking.schedule,
            viewer_booking=booking,
            bookings_count=getattr(booking, "schedule_bookings_count", None),
        ),
        "hold_type": None if booking.hold_type == "none" else booking.hold_type,
        "hold_value": booking.hold_value,
        "hold_status": booking.hold_status,
        "cancelled_at": booking.cancelled_at.isoformat() if booking.cancelled_at else None,
        "cancellation_reason": booking.cancellation_reason,
        "attendance": attendance_payload,
    }


def serialize_attendance(attendance) -> dict:
    return {
        "id": str(attendance.id),
        "booking_id": str(attendance.booking_id),
        "schedule_id": str(attendance.schedule_id),
        "student_id": str(attendance.student_id),
        "student_name": attendance.student.account.name,
        "status": attendance.status,
        "checked_in_at": attendance.checked_in_at.isoformat() if attendance.checked_in_at else None,
        "operated_by_id": str(attendance.operated_by_id),
        "deduction_type": None if attendance.deduction_type == "none" else attendance.deduction_type,
        "deduction_value": attendance.deduction_value,
        "deducted_at": attendance.deducted_at.isoformat() if attendance.deducted_at else None,
    }
