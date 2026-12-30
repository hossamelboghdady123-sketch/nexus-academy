from django.urls import path
from .views import (
    CourseListCreateAPIView,
    CourseDetailAPIView,
    CourseSectionListCreateAPIView,
    LessonListCreateAPIView,
    EnrollmentCreateAPIView,
    MyEnrollmentsAPIView,
    LessonProgressAPIView,
    CourseQuizListAPIView,
    QuizAttemptCreateAPIView,
    QuizSubmitAPIView,
)

urlpatterns = [
    path("", CourseListCreateAPIView.as_view(), name="course-list-create"),
    path("<int:pk>/", CourseDetailAPIView.as_view(), name="course-detail"),

    path("<int:course_id>/sections/",
         CourseSectionListCreateAPIView.as_view(), name="section-list-create"),

    path("sections/<int:section_id>/lessons/",
         LessonListCreateAPIView.as_view(), name="lesson-list-create"),

    path("<int:course_id>/enroll/",
         EnrollmentCreateAPIView.as_view(), name="course-enroll"),

    path("my-enrollments/",
         MyEnrollmentsAPIView.as_view(), name="my-enrollments"),

    path("lessons/<int:lesson_id>/progress/",
         LessonProgressAPIView.as_view(), name="lesson-progress"),

    path("<int:course_id>/quizzes/",
         CourseQuizListAPIView.as_view(), name="course-quizzes"),

    path("quizzes/<int:quiz_id>/attempts/",
         QuizAttemptCreateAPIView.as_view(), name="quiz-attempt-create"),

    path("attempts/<int:attempt_id>/submit/",
         QuizSubmitAPIView.as_view(), name="quiz-submit"),
]
