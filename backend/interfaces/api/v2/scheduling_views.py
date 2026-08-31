from django.db.models import F, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import NotFound, PermissionDenied as FrameworkPermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, PolymorphicProxySerializer, extend_schema

from application.commands.v2_scheduling import (
    batch_record_attendance,
    cancel_booking,
    cancel_schedule,
    complete_schedule,
    correct_attendance,
    create_booking,
    create_recurring_schedules,
    create_schedule,
    publish_schedule,
    record_attendance,
    update_schedule,
)
from application.errors import ValidationError
from application.queries.v2_scheduling import (
    attendance_stats_queryset,
    booking_for_serialization,
    schedule_queryset as _schedule_queryset,
    visible_attendance as _visible_attendance,
    visible_bookings as _visible_bookings,
    visible_schedules as _visible_schedules,
)
from apps.accounts.models import UserAccount
from apps.scheduling.models import Attendance, Booking, CourseSchedule, CourseTemplate
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.schema import error_responses

from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER
from .scheduling_serializers import (
    AttendanceBatchSerializer,
    AttendanceCorrectionSerializer,
    AttendanceCreateSerializer,
    AttendanceListSerializer,
    AttendanceSerializer,
    AttendanceStatsSerializer,
    BookingCancelSerializer,
    BookingCreateSerializer,
    BookingListSerializer,
    BookingSerializer,
    RecurringScheduleResultSerializer,
    ScheduleCancelSerializer,
    ScheduleListSerializer,
    ScheduleSerializer,
    ScheduleUpdateSerializer,
    ScheduleWriteSerializer,
    serialize_attendance,
    serialize_booking,
    serialize_schedule,
)


SCHEDULING_ERRORS = error_responses(400, 401, 403, 404, 409, 500)


def _query_value(request, name: str):
    values = request.query_params.getlist(name)
    if len(values) > 1:
        raise ValidationError(details={"field": name, "code": "multiple_values"})
    return values[0] if values else None


def _positive_id_query(request, name: str):
    value = _query_value(request, name)
    if value is None:
        return None
    if not value.isascii() or not value.isdecimal() or int(value) < 1:
        raise ValidationError(details={"field": name, "code": "invalid_integer"})
    return int(value)


class V2ScheduleCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_schedules_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("starts_from", str), OpenApiParameter("starts_before", str),
            OpenApiParameter("store_id", int), OpenApiParameter("trainer_id", int),
            OpenApiParameter("category", str, enum=CourseTemplate.Category.values),
            OpenApiParameter("status", str, enum=CourseSchedule.Status.values),
            OpenApiParameter("available", bool, description="为 true 时仅返回尚可发起预约的已发布未来场次"),
            OpenApiParameter("ordering", str, enum=["starts_at", "-starts_at"]),
        ],
        responses={200: ScheduleListSerializer, **SCHEDULING_ERRORS},
    )
    def get(self, request):
        allowed = {"starts_from", "starts_before", "store_id", "trainer_id", "category", "status", "available", "ordering", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        queryset = _visible_schedules(request.user)
        available = _query_value(request, "available")
        if available not in (None, "true", "false"):
            raise ValidationError(details={"field": "available", "code": "invalid_boolean"})
        if available == "true":
            now = timezone.now()
            queryset = queryset.filter(
                status=CourseSchedule.Status.PUBLISHED,
                starts_at__gt=now,
                bookings_count__lt=F("capacity"),
            ).filter(Q(booking_deadline__isnull=True) | Q(booking_deadline__gte=now))
        for parameter, lookup in [("store_id", "store_id"), ("trainer_id", "trainer_id")]:
            value = _positive_id_query(request, parameter)
            if value:
                queryset = queryset.filter(**{lookup: value})
        for parameter, lookup, choices in [
            ("category", "category_snapshot", CourseTemplate.Category.values),
            ("status", "status", CourseSchedule.Status.values),
        ]:
            value = _query_value(request, parameter)
            if value is not None:
                if value not in choices:
                    raise ValidationError(details={"field": parameter, "code": "invalid_choice"})
                queryset = queryset.filter(**{lookup: value})
        for parameter, lookup in [("starts_from", "starts_at__gte"), ("starts_before", "starts_at__lt")]:
            value = _query_value(request, parameter)
            if value:
                parsed = parse_datetime(value)
                if parsed is None:
                    raise ValidationError(details={"field": parameter, "code": "invalid_datetime"})
                queryset = queryset.filter(**{lookup: parsed})
        ordering = _query_value(request, "ordering") or "starts_at"
        if ordering not in ["starts_at", "-starts_at"]:
            raise ValidationError(details={"field": "ordering", "code": "invalid_choice"})
        return self.paginated_response(
            request, queryset.order_by(ordering, "id"), serialize_schedule,
        )

    @extend_schema(
        operation_id="v2_schedules_create", request=ScheduleWriteSerializer,
        responses={
            201: PolymorphicProxySerializer(
                component_name="ScheduleCreateResult",
                serializers=[ScheduleSerializer, RecurringScheduleResultSerializer],
                resource_type_field_name=None,
            ),
            **SCHEDULING_ERRORS,
        },
    )
    def post(self, request):
        data = self.validate(ScheduleWriteSerializer(data=request.data))
        common = {
            "actor_account_id": request.user.id,
            "course_template_id": data["course_template_id"],
            "store_id": data["store_id"], "room_id": data["room_id"],
            "trainer_account_id": data["trainer_id"], "capacity": data.get("capacity"),
            "publish": data["publish"],
        }
        if data["mode"] == CourseSchedule.CreationMode.RECURRING:
            recurrence = data["recurrence"]
            schedules = create_recurring_schedules(**common, **recurrence)
            schedules = list(_schedule_queryset().filter(id__in=[item.id for item in schedules]).order_by("starts_at", "id"))
            return Response({"created_count": len(schedules), "results": [serialize_schedule(item) for item in schedules]}, status=201)
        schedule = create_schedule(
            **common, starts_at=data["starts_at"], ends_at=data["ends_at"],
            booking_deadline=data.get("booking_deadline"),
        )
        schedule = _schedule_queryset().get(id=schedule.id)
        return Response(serialize_schedule(schedule), status=201)


class V2ScheduleDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def _get(self, request, schedule_id):
        schedule = _visible_schedules(request.user).filter(id=schedule_id).first()
        if schedule is None:
            raise NotFound()
        return schedule

    @extend_schema(operation_id="v2_schedules_retrieve", responses={200: ScheduleSerializer, **SCHEDULING_ERRORS})
    def get(self, request, schedule_id: int):
        return Response(serialize_schedule(self._get(request, schedule_id)))

    @extend_schema(operation_id="v2_schedules_update", request=ScheduleUpdateSerializer, responses={200: ScheduleSerializer, **SCHEDULING_ERRORS})
    def patch(self, request, schedule_id: int):
        self._get(request, schedule_id)
        data = self.validate(ScheduleUpdateSerializer(data=request.data, partial=True))
        if "trainer_id" in data:
            data["trainer_account_id"] = data.pop("trainer_id")
        schedule = update_schedule(actor_account_id=request.user.id, schedule_id=schedule_id, values=data)
        return Response(serialize_schedule(_schedule_queryset().get(id=schedule.id)))


class V2SchedulePublishView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_schedules_publish", request=None, responses={200: ScheduleSerializer, **SCHEDULING_ERRORS})
    def post(self, request, schedule_id: int):
        schedule = publish_schedule(actor_account_id=request.user.id, schedule_id=schedule_id)
        return Response(serialize_schedule(_schedule_queryset().get(id=schedule.id)))


class V2ScheduleCancelView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_schedules_cancel", request=ScheduleCancelSerializer, responses={200: ScheduleSerializer, **SCHEDULING_ERRORS})
    def post(self, request, schedule_id: int):
        data = self.validate(ScheduleCancelSerializer(data=request.data))
        schedule = cancel_schedule(actor_account_id=request.user.id, schedule_id=schedule_id, cancellation_reason=data["reason"])
        return Response(serialize_schedule(_schedule_queryset().get(id=schedule.id)))


class V2ScheduleCompleteView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_schedules_complete", request=None, responses={200: ScheduleSerializer, **SCHEDULING_ERRORS})
    def post(self, request, schedule_id: int):
        schedule = complete_schedule(actor_account_id=request.user.id, schedule_id=schedule_id)
        return Response(serialize_schedule(_schedule_queryset().get(id=schedule.id)))


class V2BookingCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_bookings_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("schedule_id", int),
            OpenApiParameter("status", str, enum=Booking.Status.values),
        ],
        responses={200: BookingListSerializer, **SCHEDULING_ERRORS},
    )
    def get(self, request):
        unknown = set(request.query_params) - {"schedule_id", "status", "page"}
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        queryset = _visible_bookings(request.user)
        schedule_id = _positive_id_query(request, "schedule_id")
        if schedule_id is not None:
            queryset = queryset.filter(schedule_id=schedule_id)
        status = _query_value(request, "status")
        if status is not None:
            if status not in Booking.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status)
        return self.paginated_response(
            request,
            queryset.order_by("schedule__starts_at", "id"),
            serialize_booking,
        )

    @extend_schema(operation_id="v2_bookings_create", request=BookingCreateSerializer, responses={201: BookingSerializer, **SCHEDULING_ERRORS})
    def post(self, request):
        data = self.validate(BookingCreateSerializer(data=request.data))
        student_id = data.get("student_id")
        if request.user.platform_role == UserAccount.PlatformRole.STUDENT:
            student_id = request.user.student_profile.id
        if student_id is None:
            raise ValidationError(details={"field": "student_id", "code": "required"})
        booking = create_booking(
            actor_account_id=request.user.id, schedule_id=data["schedule_id"], student_id=student_id,
        )
        created = booking_for_serialization(booking.id)
        return Response(serialize_booking(created), status=201)


class V2BookingCancelView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_bookings_cancel", request=BookingCancelSerializer, responses={200: BookingSerializer, **SCHEDULING_ERRORS})
    def post(self, request, booking_id: int):
        data = self.validate(BookingCancelSerializer(data=request.data))
        booking = cancel_booking(
            actor_account_id=request.user.id, booking_id=booking_id, cancellation_reason=data["reason"],
        )
        return Response(serialize_booking(_visible_bookings(request.user).get(id=booking.id)))


class V2StudentCheckInView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_student_check_in",
        request=None,
        responses={200: AttendanceSerializer, **SCHEDULING_ERRORS},
    )
    def post(self, request, booking_id: int):
        if request.data:
            raise ValidationError(details={"field": "request", "code": "must_be_empty"})
        if request.user.platform_role != UserAccount.PlatformRole.STUDENT:
            raise FrameworkPermissionDenied()
        booking = _visible_bookings(request.user).filter(id=booking_id).first()
        if booking is None:
            raise NotFound()
        attendance = record_attendance(
            actor_account_id=request.user.id,
            booking_id=booking.id,
            status=Attendance.Status.PRESENT,
        )
        return Response(serialize_attendance(_visible_attendance(request.user).get(id=attendance.id)))


class V2AttendanceCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_attendance_list", parameters=[PAGE_PARAMETER, OpenApiParameter("schedule_id", int, required=True)],
        responses={200: AttendanceListSerializer, **SCHEDULING_ERRORS},
    )
    def get(self, request):
        unknown = set(request.query_params) - {"schedule_id", "page"}
        schedule_id = _positive_id_query(request, "schedule_id")
        if unknown or schedule_id is None:
            raise ValidationError(details={"field": "schedule_id", "code": "required_or_unknown"})
        attendances = _visible_attendance(request.user).filter(schedule_id=schedule_id)
        return self.paginated_response(
            request,
            attendances.order_by("student__account__name", "id"),
            serialize_attendance,
        )

    @extend_schema(operation_id="v2_attendance_create", request=AttendanceCreateSerializer, responses={201: AttendanceSerializer, **SCHEDULING_ERRORS})
    def post(self, request):
        data = self.validate(AttendanceCreateSerializer(data=request.data))
        attendance = record_attendance(actor_account_id=request.user.id, **data)
        return Response(serialize_attendance(_visible_attendance(request.user).get(id=attendance.id)), status=201)


class V2AttendanceBatchView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_attendance_batch", request=AttendanceBatchSerializer, responses={200: AttendanceListSerializer, **SCHEDULING_ERRORS})
    def post(self, request, schedule_id: int):
        data = self.validate(AttendanceBatchSerializer(data=request.data))
        attendances = batch_record_attendance(
            actor_account_id=request.user.id, schedule_id=schedule_id, entries=data["entries"],
        )
        visible = {item.id: item for item in _visible_attendance(request.user).filter(id__in=[item.id for item in attendances])}
        return Response({"results": [serialize_attendance(visible[item.id]) for item in attendances]})


class V2AttendanceCorrectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_attendance_correct", request=AttendanceCorrectionSerializer, responses={200: AttendanceSerializer, **SCHEDULING_ERRORS})
    def post(self, request, attendance_id: int):
        data = self.validate(AttendanceCorrectionSerializer(data=request.data))
        attendance = correct_attendance(actor_account_id=request.user.id, attendance_id=attendance_id, **data)
        return Response(serialize_attendance(_visible_attendance(request.user).get(id=attendance.id)))


class V2AttendanceStatsView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_attendance_stats",
        parameters=[OpenApiParameter("student_id", int), OpenApiParameter("schedule_id", int)],
        responses={200: AttendanceStatsSerializer, **SCHEDULING_ERRORS},
    )
    def get(self, request):
        unknown = set(request.query_params) - {"student_id", "schedule_id"}
        if unknown:
            raise ValidationError(details={"fields": {name: [{"code": "unknown_field"}] for name in sorted(unknown)}})
        attendances = attendance_stats_queryset(request.user)
        student_id = _positive_id_query(request, "student_id")
        schedule_id = _positive_id_query(request, "schedule_id")
        if student_id is not None:
            attendances = attendances.filter(student_id=student_id)
        if schedule_id is not None:
            attendances = attendances.filter(schedule_id=schedule_id)
        rows = list(attendances.order_by("student_id", "-schedule__starts_at", "-id"))
        student_groups = {}
        schedule_groups = {}
        for item in rows:
            student_groups.setdefault(item.student_id, []).append(item)
            schedule_groups.setdefault(item.schedule_id, []).append(item)
        students = []
        for student_id, items in student_groups.items():
            counts = {status: sum(row.status == status for row in items) for status in Attendance.Status.values}
            denominator = sum(counts.values())
            streak = 0
            for row in items:
                if row.status not in [Attendance.Status.PRESENT, Attendance.Status.LATE]:
                    break
                streak += 1
            students.append({
                "student_id": str(student_id), "student_name": items[0].student.account.name,
                "attendance_rate": round((counts["present"] + counts["late"]) / denominator * 100, 1) if denominator else None,
                "late_count": counts["late"], "leave_count": counts["leave"], "consecutive_attendance": streak,
            })
        schedules = []
        for schedule_id, items in schedule_groups.items():
            attended = sum(item.status in [Attendance.Status.PRESENT, Attendance.Status.LATE] for item in items)
            roster = len(items)
            schedules.append({
                "schedule_id": str(schedule_id), "course_name": items[0].schedule.course_name_snapshot,
                "booked_count": len(items[0].schedule.active_bookings),
                "attended_count": attended,
                "attendance_rate": round(attended / roster * 100, 1) if roster else None,
            })
        return Response({"students": students, "schedules": schedules})
