from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Address, User


@admin.register(User)
class MarketVerseUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("MarketVerse", {"fields": ("role", "phone")}),)
    list_display = ("username", "email", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "city", "state", "is_default")
    search_fields = ("full_name", "user__username", "city", "postal_code")
