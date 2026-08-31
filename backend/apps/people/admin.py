from django.contrib import admin

from .models import (
    BodyAssessment,
    MembershipEntitlement,
    MembershipEntitlementChange,
    StudentProfile,
    StudentRegistrationApplication,
)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "company", "home_store", "primary_trainer", "status")
    list_filter = ("status", "company", "home_store")


@admin.register(MembershipEntitlement)
class MembershipEntitlementAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "kind", "starts_on", "expires_on", "balance")
    list_filter = ("kind", "company")


@admin.register(MembershipEntitlementChange)
class MembershipEntitlementChangeAdmin(admin.ModelAdmin):
    list_display = ("id", "entitlement", "kind", "actor", "operated_at")
    list_filter = ("kind", "company")
    readonly_fields = ("company", "entitlement", "kind", "before_snapshot", "after_snapshot", "reason", "actor", "operated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(BodyAssessment)
class BodyAssessmentAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "assess_date", "recorder", "updated_at")
    list_filter = ("company", "assess_date")
    search_fields = ("student__account__name", "student__account__mobile")


@admin.register(StudentRegistrationApplication)
class StudentRegistrationApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "company", "home_store", "name", "mobile", "status", "reviewed_by", "reviewed_at")
    list_filter = ("status", "company", "home_store")
    search_fields = ("name", "mobile")
    readonly_fields = (
        "company", "home_store", "name", "mobile", "password_hash", "tracking_token_hash",
        "status", "reviewed_by", "reviewed_at", "rejection_reason", "created_student",
        "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
