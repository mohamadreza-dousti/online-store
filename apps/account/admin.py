from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, Address


@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = (
        "phone_number",
        "first_name",
        "last_name",
        "is_phone_verified",
        "is_active",
        "is_staff",
        "date_joined",
    )

    list_filter = (
        "is_phone_verified",
        "is_active",
        "is_staff",
        "date_joined",
    )

    search_fields = (
        "phone_number",
        "first_name",
        "last_name",
    )

    ordering = ("-date_joined",)

    readonly_fields = (
        "date_joined",
        "last_login",
    )

    fieldsets = (
        ("اطلاعات کاربر", {
            "fields": (
                "phone_number",
                "password",
            )
        }),
        ("اطلاعات شخصی", {
            "fields": (
                "first_name",
                "last_name",
            )
        }),
        ("وضعیت حساب", {
            "fields": (
                "is_phone_verified",
                "is_active",
                "is_staff",
                "is_superuser",
            )
        }),
        ("دسترسی‌ها", {
            "fields": (
                "groups",
                "user_permissions",
            )
        }),
        ("تاریخ‌ها", {
            "fields": (
                "last_login",
                "date_joined",
            )
        }),
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "title",
        "recipient_name",
        "city",
        "is_default",
    )

    search_fields = (
        "user__phone_number",
        "recipient_name",
        "city",
    )

    list_filter = (
        "province",
        "city",
        "is_default",
    )