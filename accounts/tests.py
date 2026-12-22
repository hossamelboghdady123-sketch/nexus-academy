from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from .models import User


class RegistrationTests(APITestCase):

    def test_student_registration(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_student",
                "email": "student@example.com",
                "password": "StrongPass2026!"
            }
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            User.objects.filter(username="new_student").exists()
        )

    def test_registration_without_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "invalid_student",
                "email": "invalid@example.com"
            }
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class AuthenticationTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="student_one",
            email="one@example.com",
            password="StrongPass2026!"
        )

    def test_token_creation(self):
        response = self.client.post(
            "/api/token/",
            {
                "username": "student_one",
                "password": "StrongPass2026!"
            }
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_student_can_only_see_own_data(self):
        another_user = User.objects.create_user(
            username="student_two",
            email="two@example.com",
            password="StrongPass2026!"
        )

        token, _ = Token.objects.get_or_create(user=self.user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {token.key}"
        )

        response = self.client.get(reverse("user-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.user.id)
        self.assertNotEqual(response.data[0]["id"], another_user.id)
