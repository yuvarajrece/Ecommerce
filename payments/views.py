from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from ecommerce_api.utils import success_response
from orders.models import Order
from users.permissions import IsAdmin

from .models import Payment
from .serializers import InitiatePaymentSerializer, PaymentSerializer, PaymentStatusUpdateSerializer


class InitiatePaymentView(APIView):
    """POST /api/v1/payments/initiate/ — create a payment record for an order."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = InitiatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = get_object_or_404(
            Order,
            id=serializer.validated_data["order_id"],
            customer=request.user,
        )

        if order.status not in (Order.Status.PENDING, Order.Status.CONFIRMED):
            return success_response(
                message=f'Cannot pay for an order with status "{order.status}".',
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        method = serializer.validated_data["payment_method"]
        transaction_id = serializer.validated_data.get("transaction_id") or None

        payment = Payment.objects.create(
            order=order,
            payment_method=method,
            transaction_id=transaction_id,
            amount=order.total_amount,
            status=Payment.Status.PENDING,
        )

        # Auto-confirm the order unless it's COD (confirmed only on delivery).
        if order.status == Order.Status.PENDING and method != Payment.Method.CASH_ON_DELIVERY:
            order.status = Order.Status.CONFIRMED
            order.save(update_fields=["status"])

        return success_response(
            data=PaymentSerializer(payment).data,
            message="Payment initiated.",
            status_code=status.HTTP_201_CREATED,
        )


class CustomerPaymentListView(generics.ListAPIView):
    """GET /api/v1/payments/"""

    serializer_class = PaymentSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Payment.objects.filter(order__customer=self.request.user).select_related("order")


class CustomerPaymentDetailView(generics.RetrieveAPIView):
    """GET /api/v1/payments/<id>/ — admins can retrieve any payment."""

    serializer_class = PaymentSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        qs = Payment.objects.select_related("order")
        if not self.request.user.is_admin:
            qs = qs.filter(order__customer=self.request.user)
        return qs


# ---------------------------------------------------------------------------
# Admin views
# ---------------------------------------------------------------------------


class AdminPaymentListView(generics.ListAPIView):
    """GET /api/v1/payments/admin/"""

    queryset = Payment.objects.select_related("order", "order__customer").all()
    serializer_class = PaymentSerializer
    permission_classes = (IsAuthenticated, IsAdmin)


class AdminPaymentUpdateView(generics.UpdateAPIView):
    """PATCH /api/v1/payments/admin/<id>/"""

    queryset = Payment.objects.all()
    serializer_class = PaymentStatusUpdateSerializer
    permission_classes = (IsAuthenticated, IsAdmin)
    http_method_names = ["patch"]

    def perform_update(self, serializer):
        payment = serializer.save()
        # Set paid_at automatically when an admin marks the payment as successful.
        if payment.status == Payment.Status.SUCCESS and not payment.paid_at:
            payment.paid_at = timezone.now()
            payment.save(update_fields=["paid_at"])

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return success_response(
            data=PaymentSerializer(self.get_object()).data,
            message="Payment updated.",
        )
