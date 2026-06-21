from django.contrib import admin

from agencies.models import Agency


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "is_active", "is_deleted", "created_at")
    list_filter = ("is_active", "is_deleted")
    search_fields = ("name", "code", "contact_email")
    readonly_fields = ("created_at", "updated_at", "deleted_at", "deleted_by")
    prepopulated_fields = {"code": ("name",)}
