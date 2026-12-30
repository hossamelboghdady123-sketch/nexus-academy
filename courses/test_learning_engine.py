from django.test import TestCase
from rest_framework.test import APIClient
from accounts.models import User
from .models import (
    Course, CourseSection, Lesson, Enrollment,
    Quiz, Question, Choice, QuizAttempt
)


class LearningEngineTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(
            username="test_instructor", email="instructor@test.local", password="TestPass123!",
            role="INSTRUCTOR"
        )
        self.student = User.objects.create_user(
            username="test_student", email="student@test.local", password="TestPass123!",
            role="STUDENT"
        )
        self.other_student = User.objects.create_user(
            username="other@test.local", password="TestPass123!",
            role="STUDENT"
        )

        self.course = Course.objects.create(
            title="Test Course", instructor=self.instructor,
            price=0, is_published=True
        )
        self.section = CourseSection.objects.create(
            course=self.course, title="Section",
            order=1, is_published=True
        )
        self.lesson = Lesson.objects.create(
            section=self.section, title="Lesson",
            content="Test content", content_type="TEXT",
            order=1, is_preview=True, is_published=True
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student, course=self.course,
            status=Enrollment.Status.ACTIVE
        )
        self.quiz = Quiz.objects.create(
            course=self.course, title="Test Quiz",
            passing_score=50, is_published=True
        )
        self.question = Question.objects.create(
            quiz=self.quiz, text="What is Linux?",
            question_type="SINGLE", points=1, order=1
        )
        self.correct = Choice.objects.create(
            question=self.question, text="Operating System",
            is_correct=True, order=1
        )
        self.wrong = Choice.objects.create(
            question=self.question, text="Web Browser",
            is_correct=False, order=2
        )

        self.client = APIClient()
        self.client.defaults["HTTP_HOST"] = "localhost"
        self.client.force_authenticate(user=self.student)

    def test_student_can_enroll_in_free_course(self):
        response = self.client.post(
            f"/api/courses/{self.course.id}/enroll/"
        )
        self.assertIn(response.status_code, [200, 201])

    def test_student_sees_only_own_enrollments(self):
        Enrollment.objects.create(
            student=self.other_student, course=self.course,
            status=Enrollment.Status.ACTIVE
        )
        response = self.client.get("/api/courses/my-enrollments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["student"], self.student.id)

    def test_student_can_save_lesson_progress(self):
        response = self.client.post(
            f"/api/courses/lessons/{self.lesson.id}/progress/",
            {"is_completed": True, "last_position_seconds": 0},
            format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_completed"])

    def test_quiz_does_not_reveal_correct_answers(self):
        response = self.client.get(
            f"/api/courses/{self.course.id}/quizzes/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("is_correct", str(response.data))

    def test_student_can_submit_quiz_and_pass(self):
        attempt_response = self.client.post(
            f"/api/courses/quizzes/{self.quiz.id}/attempts/"
        )
        self.assertEqual(attempt_response.status_code, 201)
        attempt_id = attempt_response.data["id"]

        response = self.client.post(
            f"/api/courses/attempts/{attempt_id}/submit/",
            {"answers": [{
                "question": self.question.id,
                "selected_choice_ids": [self.correct.id]
            }]},
            format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["passed"])
        self.assertEqual(float(response.data["score"]), 100.0)

    def test_student_cannot_submit_another_students_attempt(self):
        attempt = QuizAttempt.objects.create(
            quiz=self.quiz, student=self.other_student
        )
        response = self.client.post(
            f"/api/courses/attempts/{attempt.id}/submit/",
            {"answers": []},
            format="json"
        )
        self.assertIn(response.status_code, [403, 404])

    def test_duplicate_choices_are_rejected(self):
        attempt = QuizAttempt.objects.create(
            quiz=self.quiz, student=self.student
        )
        response = self.client.post(
            f"/api/courses/attempts/{attempt.id}/submit/",
            {"answers": [{
                "question": self.question.id,
                "selected_choice_ids": [self.correct.id, self.correct.id]
            }]},
            format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_single_question_rejects_multiple_choices(self):
        attempt = QuizAttempt.objects.create(
            quiz=self.quiz, student=self.student
        )
        response = self.client.post(
            f"/api/courses/attempts/{attempt.id}/submit/",
            {"answers": [{
                "question": self.question.id,
                "selected_choice_ids": [self.correct.id, self.wrong.id]
            }]},
            format="json"
        )
        self.assertEqual(response.status_code, 400)
    def test_unenrolled_student_cannot_see_paid_lessons(self):
        self.course.price = 750
        self.course.save()
        self.lesson.is_preview = False
        self.lesson.save()
        self.enrollment.delete()

        response = self.client.get(
            f"/api/courses/sections/{self.section.id}/lessons/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)

    def test_unenrolled_student_can_see_preview_lesson(self):
        self.course.price = 750
        self.course.save()
        self.lesson.is_preview = True
        self.lesson.save()
        self.enrollment.delete()

        response = self.client.get(
            f"/api/courses/sections/{self.section.id}/lessons/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
