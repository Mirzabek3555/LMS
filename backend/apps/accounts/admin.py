"""Accounts Django Admin."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ActivityLog, OTPVerification, User, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["email", "full_name", "role", "center", "is_verified", "is_active", "created_at"]
    list_filter = ["role", "is_active", "is_verified", "center", "language"]
    search_fields = ["email", "first_name", "last_name", "phone"]
    ordering = ["-created_at"]
    readonly_fields = ["id", "created_at", "updated_at", "last_login"]

    fieldsets = (
        ("Login Info", {"fields": ("id", "email", "password", "phone")}),
        ("Personal Info", {"fields": ("first_name", "last_name")}),
        ("Role & Center", {"fields": ("role", "center")}),
        ("Status", {"fields": ("is_active", "is_staff", "is_superuser", "is_verified")}),
        ("Preferences", {"fields": ("language", "timezone")}),
        ("Telegram", {"fields": ("telegram_chat_id", "telegram_username")}),
        ("Timestamps", {"fields": ("created_at", "updated_at", "last_login")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "center", "password1", "password2"),
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "city", "country", "experience_years"]
    search_fields = ["user__email", "user__first_name", "user__last_name"]
    raw_id_fields = ["user"]


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):
    list_display = ["user", "otp_type", "code", "is_used", "attempts", "expires_at", "created_at"]
    list_filter = ["otp_type", "is_used"]
    search_fields = ["user__email"]
    readonly_fields = ["id", "created_at"]


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ["user", "action", "ip_address", "created_at"]
    list_filter = ["action"]
    search_fields = ["user__email", "action"]
    readonly_fields = ["id", "created_at"]
