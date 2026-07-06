from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from products.models import Category, Product
from users.models import User

from .models import Cart, CartItem


class CartTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="cust@example.com", name="Customer", password="StrongPass123!"
        )
        self.client.force_authenticate(self.customer)
        category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            name="Widget", category=category, price=Decimal("10.00"), stock=5
        )

    def test_get_cart_creates_empty_cart(self):
        response = self.client.get(reverse("cart"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["total_items"], 0)
        self.assertTrue(Cart.objects.filter(customer=self.customer).exists())

    def test_add_item_to_cart(self):
        response = self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 2}
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["data"]["total_items"], 2)
        self.assertEqual(response.data["data"]["total_price"], "20.00")

    def test_adding_same_item_increments_quantity(self):
        self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 2}
        )
        response = self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 1}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        item = CartItem.objects.get(product=self.product)
        self.assertEqual(item.quantity, 3)

    def test_cannot_add_more_than_stock(self):
        response = self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 99}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # The bug fix: a 400 response must report success: False.
        self.assertFalse(response.data["success"])

    def test_remove_item(self):
        self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 1}
        )
        item = CartItem.objects.get(product=self.product)
        response = self.client.delete(reverse("cart-item-detail", args=[item.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(CartItem.objects.filter(id=item.id).exists())

    def test_clear_cart(self):
        self.client.post(
            reverse("cart-item-add"), {"product_id": str(self.product.id), "quantity": 1}
        )
        response = self.client.delete(reverse("cart"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(CartItem.objects.count(), 0)
