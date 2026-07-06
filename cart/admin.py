from django.contrib import admin

from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ("subtotal",)


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("customer", "total_items", "total_price", "updated_at")
    readonly_fields = ("id", "total_price", "total_items", "created_at", "updated_at")
    inlines = (CartItemInline,)
