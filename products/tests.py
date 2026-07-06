from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User

from .models import Category, Product


class ProductPermissionTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@example.com", name="Admin", password="StrongPass123!"
        )
        self.customer = User.objects.create_user(
            email="cust@example.com", name="Customer", password="StrongPass123!"
        )
        self.category = Category.objects.create(name="Electronics")
        self.active_product = Product.objects.create(
            name="Widget", category=self.category, price=Decimal("9.99"), stock=10
        )
        self.inactive_product = Product.objects.create(
            name="Discontinued", category=self.category, price=Decimal("1.00"),
            stock=0, is_active=False,
        )

    def test_customer_only_sees_active_products(self):
        self.client.force_authenticate(self.customer)
        response = self.client.get(reverse("product-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [p["name"] for p in response.data["results"]]
        self.assertIn("Widget", names)
        self.assertNotIn("Discontinued", names)

    def test_customer_cannot_create_product(self):
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            reverse("product-list"),
            {"name": "New", "category": self.category.id, "price": "5.00", "stock": 5},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_product(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("product-list"),
            {"name": "New", "category": self.category.id, "price": "5.00", "stock": 5},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_delete_deactivates_instead_of_deleting(self):
        self.client.force_authenticate(self.admin)
        url = reverse("product-detail", args=[self.active_product.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.active_product.refresh_from_db()
        self.assertFalse(self.active_product.is_active)

    def test_negative_price_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            reverse("product-list"),
            {"name": "Bad", "category": self.category.id, "price": "-5.00", "stock": 5},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
