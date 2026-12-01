from django.contrib import admin

from .models import Coupon, Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product_name",
        "variant_description",
        "quantity",
        "unit_price",
        "subtotal",
    )


class StatusInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "user",
        "total_amount",
        "status",
        "payment_mode",
        "created_at",
    )
    list_filter = ("status", "payment_mode", "created_at")
    search_fields = ("order_number", "user__username", "user__email")
    inlines = (OrderItemInline, StatusInline)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "discount_percent",
        "min_order_value",
        "expiry_date",
        "times_used",
        "usage_limit",
        "is_active",
    )
    list_filter = ("is_active", "expiry_date")
