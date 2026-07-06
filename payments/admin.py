from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "payment_method", "amount", "status", "paid_at")
    list_filter = ("status", "payment_method")
    list_editable = ("status",)
    search_fields = ("order__id", "transaction_id")
    readonly_fields = ("id", "created_at", "updated_at")
