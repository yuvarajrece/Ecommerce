from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "product_price", "quantity", "subtotal")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "status", "total_amount", "created_at")
    list_filter = ("status",)
    list_editable = ("status",)
    search_fields = ("customer__email",)
    readonly_fields = ("id", "total_amount", "created_at", "updated_at")
    inlines = (OrderItemInline,)
