from django.contrib import admin

from .models import (
    Attendance,
    AttendanceCorrection,
    Booking,
    BookingStatusChange,
    CourseSchedule,
    CourseScheduleStatusChange,
    CourseTemplate,
)


@admin.register(CourseTemplate)
class CourseTemplateAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company", "category", "difficulty", "status", "created_at")
    list_filter = ("company", "category", "difficulty", "status")
    search_fields = ("name", "description")


@admin.register(CourseSchedule)
class CourseScheduleAdmin(admin.ModelAdmin):
    list_display = ("id", "course_name_snapshot", "store", "room", "trainer", "starts_at", "status")
    list_filter = ("company", "store", "status", "creation_mode")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "schedule", "student", "status", "hold_status", "booked_at")
    list_filter = ("company", "status", "hold_status")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("id", "schedule", "student", "status", "checked_in_at", "operated_by")
    list_filter = ("company", "status")


admin.site.register(CourseScheduleStatusChange)
admin.site.register(BookingStatusChange)
admin.site.register(AttendanceCorrection)
