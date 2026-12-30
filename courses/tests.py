from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Course

User = get_user_model()


class CourseAPITests(APITestCase):

    def setUp(self):
        self.instructor = User.objects.create_user(
            username="instructor_one",
            email="instructor1@nexus.local",
            password="TestPassword_123!",
            role="INSTRUCTOR"
        )

        self.other_instructor = User.objects.create_user(
            username="instructor_two",
            email="instructor2@nexus.local",
            password="TestPassword_123!",
            role="INSTRUCTOR"
        )

        self.student = User.objects.create_user(
            username="student_one",
            email="student1@nexus.local",
            password="TestPassword_123!",
            role="STUDENT"
        )

        self.course = Course.objects.create(
            title="Linux Fundamentals",
            description="Learn Linux basics",
            instructor=self.instructor,
            price=500,
            is_published=True
        )

        self.unpublished_course = Course.objects.create(
            title="Private Course",
            description="Draft course",
            instructor=self.instructor,
            price=300,
            is_published=False
        )

    def test_anonymous_can_list_published_courses(self):
        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_student_can_view_published_course(self):
        response = self.client.get(
            f"/api/courses/{self.course.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_student_cannot_create_course(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.post(
            "/api/courses/",
            {
                "title": "Student Course",
                "description": "Not allowed",
                "price": 100
            },
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_instructor_can_create_course(self):
        self.client.force_authenticate(user=self.instructor)
        response = self.client.post(
            "/api/courses/",
            {
                "title": "Docker Basics",
                "description": "Learn Docker",
                "price": 700
            },
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["instructor"], self.instructor.id)

    def test_instructor_cannot_edit_another_instructors_course(self):
        self.client.force_authenticate(user=self.other_instructor)
        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"price": 100},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_instructor_can_edit_own_course(self):
        self.client.force_authenticate(user=self.instructor)
        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"price": "750.00"},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_student_cannot_edit_course(self):
        self.client.force_authenticate(user=self.student)
        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"price": "100.00"},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
