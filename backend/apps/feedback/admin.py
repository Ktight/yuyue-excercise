from django.contrib import admin

from .models import StageReport, StudentFeedback


@admin.register(StudentFeedback)
class StudentFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "class_record", "feeling", "created_at", "updated_at")
    list_filter = ("company", "feeling")
    readonly_fields = ("company", "class_record", "student", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StageReport)
class StageReportAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "generated_by", "version", "status", "start_date", "end_date")
    list_filter = ("company", "status")
    readonly_fields = [field.name for field in StageReport._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
