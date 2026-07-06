from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from cart.models import Cart, CartItem
from products.models import Category, Product
from users.models import User

from .models import Order


class CheckoutTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="cust@example.com", name="Customer", password="StrongPass123!"
        )
        self.client.force_authenticate(self.customer)
        category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            name="Widget", category=category, price=Decimal("10.00"), stock=5
        )
        self.cart = Cart.objects.create(customer=self.customer)
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)

    def test_checkout_creates_order_and_clears_cart(self):
        response = self.client.post(reverse("checkout"), {"shipping_address": "123 Main St"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["total_amount"], "20.00")
        self.assertEqual(self.cart.items.count(), 0)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

    def test_checkout_with_empty_cart_fails(self):
        self.cart.items.all().delete()
        response = self.client.post(reverse("checkout"), {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["success"])

    def test_checkout_fails_when_stock_insufficient(self):
        CartItem.objects.filter(cart=self.cart, product=self.product).update(quantity=99)
        response = self.client.post(reverse("checkout"), {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)  # untouched

    def test_cancel_pending_order_restores_stock(self):
        checkout_response = self.client.post(reverse("checkout"), {})
        order_id = checkout_response.data["data"]["id"]

        response = self.client.post(reverse("order-cancel", args=[order_id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        order = Order.objects.get(id=order_id)
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)

    def test_cannot_cancel_non_pending_order(self):
        checkout_response = self.client.post(reverse("checkout"), {})
        order_id = checkout_response.data["data"]["id"]
        Order.objects.filter(id=order_id).update(status=Order.Status.SHIPPED)

        response = self.client.post(reverse("order-cancel", args=[order_id]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_cannot_see_others_orders(self):
        other = User.objects.create_user(
            email="other@example.com", name="Other", password="StrongPass123!"
        )
        checkout_response = self.client.post(reverse("checkout"), {})
        order_id = checkout_response.data["data"]["id"]

        self.client.force_authenticate(other)
        response = self.client.get(reverse("order-detail", args=[order_id]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
