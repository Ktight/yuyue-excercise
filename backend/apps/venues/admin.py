from django.contrib import admin

from .models import Company, Room, Store


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "registration_slug", "contact_name", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "registration_slug", "contact_name", "contact_mobile")


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "company", "contact_mobile", "status", "created_at")
    list_filter = ("status", "company")
    search_fields = ("name", "address", "contact_mobile")


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "store", "capacity", "status", "created_at")
    list_filter = ("status", "store__company")
    search_fields = ("name",)
