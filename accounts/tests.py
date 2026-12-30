from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()


class AccountAPITests(APITestCase):

    def setUp(self):
        self.student = User.objects.create_user(
            username="student_test",
            email="student_test@nexus.local",
            password="TestPassword_123!"
        )

        User.objects.create_user(
            username="instructor_test",
            email="instructor_test@nexus.local",
            password="TestPassword_123!",
            role=User.Role.INSTRUCTOR
        )

        self.admin = User.objects.create_superuser(
            username="admin_test",
            email="admin_test@nexus.local",
            password="TestPassword_123!"
        )

    def test_student_registration(self):
        response = self.client.post(
            "/api/register/",
            {
                "username": "new_student",
                "email": "new_student@nexus.local",
                "password": "StrongPassword_123!"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username="new_student")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password("StrongPassword_123!"))

    def test_registration_rejects_short_password(self):
        response = self.client.post(
            "/api/register/",
            {
                "username": "weak_student",
                "email": "weak@nexus.local",
                "password": "123"
            },
            format="json"
        )

        self.assertEqual(response.status_code, 400)

    def test_anonymous_user_cannot_list_users(self):
        response = self.client.get("/api/users/")
        self.assertEqual(response.status_code, 401)

    def test_student_can_only_see_own_account(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/users/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["username"], "student_test")

    def test_superuser_can_see_all_users(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get("/api/users/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 3)
