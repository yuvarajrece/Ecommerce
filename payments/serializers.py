from rest_framework import serializers

from orders.models import Order
from orders.serializers import OrderListSerializer

from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    order_details = OrderListSerializer(source="order", read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "order",
            "order_details",
            "payment_method",
            "transaction_id",
            "amount",
            "status",
            "paid_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "amount", "created_at", "updated_at", "order_details")


class InitiatePaymentSerializer(serializers.Serializer):
    order_id = serializers.UUIDField()
    payment_method = serializers.ChoiceField(choices=Payment.Method.choices)
    transaction_id = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_order_id(self, value):
        try:
            order = Order.objects.get(id=value)
        except Order.DoesNotExist:
            raise serializers.ValidationError("Order not found.")

        if hasattr(order, "payment"):
            raise serializers.ValidationError("A payment already exists for this order.")

        return value


class PaymentStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ("status", "transaction_id", "paid_at")
