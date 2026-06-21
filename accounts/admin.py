from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "email", "agency", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff", "agency")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = DjangoUserAdmin.fieldsets + (
        ("Agency", {"fields": ("agency", "role")}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Agency", {"fields": ("agency", "role")}),
    )
