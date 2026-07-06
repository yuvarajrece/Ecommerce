from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from cart.models import Cart
from ecommerce_api.utils import success_response
from users.permissions import IsAdmin

from .models import Order, OrderItem
from .serializers import (
    CheckoutSerializer,
    OrderListSerializer,
    OrderSerializer,
    OrderStatusUpdateSerializer,
)


class CheckoutView(APIView):
    """POST /api/v1/orders/checkout/ — convert the user's cart into an order."""

    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            cart = Cart.objects.prefetch_related("items__product").get(customer=request.user)
        except Cart.DoesNotExist:
            return success_response(message="Your cart is empty.", status_code=status.HTTP_400_BAD_REQUEST)

        cart_items = cart.items.select_related("product").all()
        if not cart_items.exists():
            return success_response(message="Your cart is empty.", status_code=status.HTTP_400_BAD_REQUEST)

        stock_errors = self._check_stock(cart_items)
        if stock_errors:
            return success_response(
                message="Stock issues: " + " | ".join(stock_errors),
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        order = Order.objects.create(
            customer=request.user,
            shipping_address=serializer.validated_data.get("shipping_address", ""),
            notes=serializer.validated_data.get("notes", ""),
        )

        self._create_order_items(order, cart_items)
        order.calculate_total()
        cart.items.all().delete()

        return success_response(
            data=OrderSerializer(order).data,
            message="Order placed successfully.",
            status_code=status.HTTP_201_CREATED,
        )

    @staticmethod
    def _check_stock(cart_items):
        errors = []
        for item in cart_items:
            if not item.product.is_active:
                errors.append(f'"{item.product.name}" is no longer available.')
            elif item.product.stock < item.quantity:
                errors.append(f'"{item.product.name}": only {item.product.stock} unit(s) left.')
        return errors

    @staticmethod
    def _create_order_items(order, cart_items):
        order_items = []
        for item in cart_items:
            order_items.append(
                OrderItem(
                    order=order,
                    product=item.product,
                    product_name=item.product.name,
                    product_price=item.product.price,
                    quantity=item.quantity,
                )
            )
            item.product.stock -= item.quantity
            item.product.save(update_fields=["stock"])
        OrderItem.objects.bulk_create(order_items)


class CustomerOrderListView(generics.ListAPIView):
    """GET /api/v1/orders/ — lists the authenticated customer's own orders."""

    serializer_class = OrderListSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user)


class CustomerOrderDetailView(generics.RetrieveAPIView):
    """GET /api/v1/orders/<id>/ — admins can retrieve any order; customers only their own."""

    serializer_class = OrderSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        qs = Order.objects.prefetch_related("items")
        if not self.request.user.is_admin:
            qs = qs.filter(customer=self.request.user)
        return qs


class OrderCancelView(APIView):
    """POST /api/v1/orders/<id>/cancel/ — cancel a pending order and restore stock."""

    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def post(self, request, pk):
        qs = Order.objects.all() if request.user.is_admin else Order.objects.filter(customer=request.user)
        order = get_object_or_404(qs, pk=pk)

        if order.status != Order.Status.PENDING:
            return success_response(
                message=f'Only PENDING orders can be cancelled (current status: "{order.status}").',
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        for item in order.items.select_related("product").all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save(update_fields=["stock"])

        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status"])
        return success_response(data=OrderSerializer(order).data, message="Order cancelled.")


# ---------------------------------------------------------------------------
# Admin views
# ---------------------------------------------------------------------------


class AdminOrderListView(generics.ListAPIView):
    """GET /api/v1/orders/admin/ — list all orders."""

    queryset = Order.objects.select_related("customer").all()
    serializer_class = OrderListSerializer
    permission_classes = (IsAuthenticated, IsAdmin)


class AdminOrderUpdateView(generics.UpdateAPIView):
    """PATCH /api/v1/orders/admin/<id>/ — update an order's status."""

    queryset = Order.objects.all()
    serializer_class = OrderStatusUpdateSerializer
    permission_classes = (IsAuthenticated, IsAdmin)
    http_method_names = ["patch"]

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        return success_response(
            data=OrderSerializer(self.get_object()).data,
            message="Order status updated.",
        )
