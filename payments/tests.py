from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from orders.models import Order
from users.models import User

from .models import Payment


class PaymentTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="cust@example.com", name="Customer", password="StrongPass123!"
        )
        self.client.force_authenticate(self.customer)
        self.order = Order.objects.create(customer=self.customer, total_amount=Decimal("50.00"))

    def test_initiate_payment_confirms_order_for_online_methods(self):
        response = self.client.post(
            reverse("payment-initiate"),
            {"order_id": str(self.order.id), "payment_method": Payment.Method.CREDIT_CARD},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)

    def test_initiate_payment_cod_does_not_auto_confirm(self):
        response = self.client.post(
            reverse("payment-initiate"),
            {"order_id": str(self.order.id), "payment_method": Payment.Method.CASH_ON_DELIVERY},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_cannot_pay_twice_for_same_order(self):
        Payment.objects.create(
            order=self.order, payment_method=Payment.Method.CREDIT_CARD, amount=self.order.total_amount
        )
        response = self.client.post(
            reverse("payment-initiate"),
            {"order_id": str(self.order.id), "payment_method": Payment.Method.PAYPAL},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_cannot_pay_for_others_order(self):
        other = User.objects.create_user(
            email="other@example.com", name="Other", password="StrongPass123!"
        )
        other_order = Order.objects.create(customer=other, total_amount=Decimal("10.00"))

        response = self.client.post(
            reverse("payment-initiate"),
            {"order_id": str(other_order.id), "payment_method": Payment.Method.CREDIT_CARD},
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_marking_success_sets_paid_at(self):
        admin = User.objects.create_superuser(
            email="admin@example.com", name="Admin", password="StrongPass123!"
        )
        payment = Payment.objects.create(
            order=self.order, payment_method=Payment.Method.CREDIT_CARD, amount=self.order.total_amount
        )
        self.client.force_authenticate(admin)
        response = self.client.patch(
            reverse("admin-payment-update", args=[payment.id]), {"status": Payment.Status.SUCCESS}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertIsNotNone(payment.paid_at)
