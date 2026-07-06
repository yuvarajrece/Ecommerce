from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class RegistrationTests(APITestCase):
    def test_register_creates_customer(self):
        url = reverse("user-register")
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="jane@example.com")
        self.assertEqual(user.role, User.Role.CUSTOMER)

    def test_register_cannot_self_assign_admin_role(self):
        """A client-supplied `role` field must never grant ADMIN access."""
        url = reverse("user-register")
        payload = {
            "name": "Sneaky",
            "email": "sneaky@example.com",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
            "role": "ADMIN",
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="sneaky@example.com")
        self.assertEqual(user.role, User.Role.CUSTOMER)

    def test_password_mismatch_rejected(self):
        url = reverse("user-register")
        payload = {
            "name": "Jane Doe",
            "email": "jane2@example.com",
            "password": "StrongPass123!",
            "password_confirm": "Different123!",
        }
        response = self.client.post(url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com", name="Test User", password="StrongPass123!"
        )

    def test_login_returns_tokens_and_user(self):
        url = reverse("user-login")
        response = self.client.post(
            url, {"email": "user@example.com", "password": "StrongPass123!"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["email"], "user@example.com")

    def test_profile_requires_authentication(self):
        url = reverse("user-profile")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_profile_retrieve_and_update(self):
        self.client.force_authenticate(self.user)
        url = reverse("user-profile")

        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["data"]["email"], "user@example.com")

        response = self.client.patch(url, {"name": "Updated Name"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "Updated Name")


class AdminUserManagementTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@example.com", name="Admin", password="StrongPass123!"
        )
        self.customer = User.objects.create_user(
            email="cust@example.com", name="Customer", password="StrongPass123!"
        )

    def test_non_admin_cannot_list_users(self):
        self.client.force_authenticate(self.customer)
        response = self.client.get(reverse("user-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_deactivate_user(self):
        self.client.force_authenticate(self.admin)
        url = reverse("user-detail", args=[self.customer.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.customer.refresh_from_db()
        self.assertFalse(self.customer.is_active)
