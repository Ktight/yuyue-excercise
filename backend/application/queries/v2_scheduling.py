"""V2 schedule, booking and attendance read scopes."""

from django.db.models import Count, Exists, OuterRef, Prefetch, Q

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.scheduling.models import Attendance, Booking, CourseSchedule


def schedule_queryset():
    return CourseSchedule.objects.select_related(
        "store", "room", "course_template", "trainer",
    ).annotate(
        bookings_count=Count("bookings", filter=Q(bookings__status=Booking.Status.BOOKED)),
    )


def visible_schedules(actor: UserAccount):
    queryset = schedule_queryset()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(
            Q(status=CourseSchedule.Status.PUBLISHED) | Q(trainer_id=actor.id),
        ).distinct()
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        viewer_booking = Booking.objects.filter(
            schedule_id=OuterRef("pk"), student__account_id=actor.id,
        )
        return queryset.annotate(viewer_has_booking=Exists(viewer_booking)).filter(
            Q(status=CourseSchedule.Status.PUBLISHED) | Q(viewer_has_booking=True),
        ).prefetch_related(Prefetch(
            "bookings",
            queryset=Booking.objects.filter(student__account_id=actor.id).order_by("id"),
            to_attr="viewer_bookings",
        ))
    raise PermissionDenied()


def visible_bookings(actor: UserAccount):
    queryset = Booking.objects.select_related(
        "student__account", "student__home_store", "schedule__store", "schedule__room",
        "schedule__course_template", "schedule__trainer", "attendance__class_record__feedback",
    ).annotate(
        schedule_bookings_count=Count(
            "schedule__bookings",
            filter=Q(schedule__bookings__status=Booking.Status.BOOKED),
        ),
    )
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(schedule__store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(schedule__trainer_id=actor.id)
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(student__account_id=actor.id)
    raise PermissionDenied()


def visible_attendance(actor: UserAccount):
    queryset = Attendance.objects.select_related(
        "student__account", "schedule", "booking", "operated_by",
    )
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(schedule__store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(schedule__trainer_id=actor.id)
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(student__account_id=actor.id)
    raise PermissionDenied()


def booking_for_serialization(booking_id: int):
    """Reload a command result with the relations required by the API serializer."""

    return Booking.objects.select_related(
        "student__account", "student__home_store", "schedule__store", "schedule__room",
        "schedule__course_template", "schedule__trainer",
    ).get(id=booking_id)


def attendance_stats_queryset(actor: UserAccount):
    """Return completed-schedule attendance with its active roster preloaded."""

    return visible_attendance(actor).filter(
        schedule__status=CourseSchedule.Status.COMPLETED,
    ).prefetch_related(Prefetch(
        "schedule__bookings",
        queryset=Booking.objects.filter(status=Booking.Status.BOOKED),
        to_attr="active_bookings",
    ))
