from django.contrib import admin

from .models import AlertReceipt


@admin.register(AlertReceipt)
class AlertReceiptAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "alert_key", "status", "disposed_at")
    list_filter = ("status",)
    readonly_fields = [field.name for field in AlertReceipt._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
