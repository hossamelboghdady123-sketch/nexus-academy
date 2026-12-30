from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import (
    Course, CourseSection, Lesson, Enrollment, LessonProgress,
    Quiz, Question, Choice, QuizAttempt, QuizAnswer
)
from .serializers import (
    CourseSerializer, CourseSectionSerializer, LessonSerializer,
    EnrollmentSerializer, LessonProgressSerializer,
    QuizPublicSerializer, QuizAttemptSerializer,
    QuizAnswerReviewSerializer
)


def manages_course(user, course):
    return user.is_authenticated and (
        user.is_superuser or course.instructor_id == user.id
    )


def active_enrollment(user, course):
    return Enrollment.objects.filter(
        student=user,
        course=course,
        status=Enrollment.Status.ACTIVE
    ).exists()


class IsInstructorOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (
            request.user.is_superuser or request.user.role == "INSTRUCTOR"
        )

    def has_object_permission(self, request, view, obj):
        course = obj if isinstance(obj, Course) else None
        if course is None:
            if isinstance(obj, CourseSection):
                course = obj.course
            elif isinstance(obj, Lesson):
                course = obj.section.course
        if course is None:
            return False
        if request.method in permissions.SAFE_METHODS:
            return course.is_published or manages_course(request.user, course)
        return manages_course(request.user, course)


class CourseListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CourseSerializer

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.is_superuser:
            return Course.objects.all()
        if user.is_authenticated and user.role == "INSTRUCTOR":
            return Course.objects.filter(instructor=user)
        return Course.objects.filter(is_published=True)

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsInstructorOrAdmin()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(instructor=self.request.user)


class CourseDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsInstructorOrAdmin]


class CourseSectionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CourseSectionSerializer

    def get_course(self):
        return get_object_or_404(Course, pk=self.kwargs["course_id"])

    def get_queryset(self):
        course = self.get_course()
        user = self.request.user
        qs = CourseSection.objects.filter(course=course)
        if manages_course(user, course):
            return qs
        if course.is_published:
            return qs.filter(is_published=True)
        return qs.none()

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsInstructorOrAdmin()]
        return [permissions.AllowAny()]

    def create(self, request, *args, **kwargs):
        course = self.get_course()
        if not manages_course(request.user, course):
            return Response(
                {"detail": "You cannot manage this course."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(course=course)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LessonSerializer

    def get_section(self):
        return get_object_or_404(
            CourseSection, pk=self.kwargs["section_id"]
        )

    def get_queryset(self):
        section = self.get_section()
        course = section.course
        user = self.request.user
        qs = Lesson.objects.filter(section=section)

        if manages_course(user, course):
            return qs
        if not course.is_published or not section.is_published:
            return qs.none()
        if user.is_authenticated and active_enrollment(user, course):
            return qs.filter(is_published=True)
        return qs.filter(is_published=True, is_preview=True)

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsInstructorOrAdmin()]
        return [permissions.AllowAny()]

    def create(self, request, *args, **kwargs):
        section = self.get_section()
        if not manages_course(request.user, section.course):
            return Response(
                {"detail": "You cannot manage this course."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(section=section)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EnrollmentCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, course_id):
        course = get_object_or_404(Course, pk=course_id, is_published=True)

        if request.user.role != "STUDENT":
            return Response(
                {"detail": "Only students can enroll."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Paid-course enrollment must go through the payment workflow.
        if course.price > 0:
            return Response(
                {"detail": "Payment is required before enrollment."},
                status=status.HTTP_402_PAYMENT_REQUIRED
            )

        enrollment, created = Enrollment.objects.get_or_create(
            student=request.user,
            course=course,
            defaults={"status": Enrollment.Status.ACTIVE}
        )

        if not created and enrollment.status == Enrollment.Status.CANCELLED:
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.save(update_fields=["status"])

        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class MyEnrollmentsAPIView(generics.ListAPIView):
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Enrollment.objects.filter(student=self.request.user)


class LessonProgressAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(
            Lesson.objects.select_related("section__course"),
            pk=lesson_id,
            is_published=True
        )
        course = lesson.section.course

        enrollment = get_object_or_404(
            Enrollment,
            student=request.user,
            course=course,
            status=Enrollment.Status.ACTIVE
        )

        position = request.data.get("last_position_seconds", 0)
        completed = request.data.get("is_completed", False)

        try:
            if isinstance(position, bool):
                raise ValueError
            position = int(position)
            if position < 0 or position > lesson.duration_seconds:
                raise ValueError
        except (TypeError, ValueError):
            return Response(
                {"detail": "Invalid lesson position."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(completed, bool):
            return Response(
                {"detail": "is_completed must be true or false."},
                status=status.HTTP_400_BAD_REQUEST
            )

        progress, _ = LessonProgress.objects.get_or_create(
            enrollment=enrollment,
            lesson=lesson
        )
        progress.last_position_seconds = position
        progress.is_completed = completed
        progress.completed_at = timezone.now() if completed else None
        progress.save()

        return Response(LessonProgressSerializer(progress).data)


class CourseQuizListAPIView(generics.ListAPIView):
    serializer_class = QuizPublicSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        course = get_object_or_404(
            Course, pk=self.kwargs["course_id"], is_published=True
        )
        if not (
            manages_course(self.request.user, course)
            or active_enrollment(self.request.user, course)
        ):
            return Quiz.objects.none()
        return Quiz.objects.filter(
            course=course, is_published=True
        ).prefetch_related("questions__choices")


class QuizAttemptCreateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, quiz_id):
        quiz = get_object_or_404(
            Quiz.objects.select_related("course"),
            pk=quiz_id,
            is_published=True
        )

        if request.user.role != "STUDENT" or not active_enrollment(
            request.user, quiz.course
        ):
            return Response(
                {"detail": "Active course enrollment is required."},
                status=status.HTTP_403_FORBIDDEN
            )

        attempts = QuizAttempt.objects.filter(
            quiz=quiz, student=request.user
        ).count()

        if quiz.max_attempts and attempts >= quiz.max_attempts:
            return Response(
                {"detail": "Maximum attempts reached."},
                status=status.HTTP_400_BAD_REQUEST
            )

        attempt = QuizAttempt.objects.create(
            quiz=quiz, student=request.user
        )
        return Response(
            QuizAttemptSerializer(attempt).data,
            status=status.HTTP_201_CREATED
        )


class QuizSubmitAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, attempt_id):
        attempt = get_object_or_404(
            QuizAttempt.objects.select_related("quiz__course"),
            pk=attempt_id,
            student=request.user
        )

        if attempt.submitted_at:
            return Response(
                {"detail": "This attempt has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        answers = request.data.get("answers")
        if not isinstance(answers, list):
            return Response(
                {"detail": "answers must be a list."},
                status=status.HTTP_400_BAD_REQUEST
            )

        questions = {
            q.id: q for q in attempt.quiz.questions.prefetch_related("choices")
        }
        total_points = sum(q.points for q in questions.values())
        earned_points = 0
        seen_questions = set()

        for item in answers:
            if not isinstance(item, dict):
                return Response(
                    {"detail": "Each answer must be an object."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                question_id = int(item["question"])
                choice_ids = item.get("selected_choice_ids", [])
                if not isinstance(choice_ids, list):
                    raise ValueError
                choice_ids = [int(value) for value in choice_ids]
            except (KeyError, TypeError, ValueError):
                return Response(
                    {"detail": "Invalid answer format."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            question = questions.get(question_id)
            if question is None or question_id in seen_questions:
                return Response(
                    {"detail": "Invalid or duplicate question."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            seen_questions.add(question_id)

            if len(choice_ids) != len(set(choice_ids)):
                return Response(
                    {"detail": "Duplicate choices are not allowed."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if question.question_type in ("SINGLE", "TRUE_FALSE") and len(choice_ids) > 1:
                return Response(
                    {"detail": "Only one choice is allowed for this question."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            selected = set(choice_ids)
            valid_choices = set(
                question.choices.values_list("id", flat=True)
            )
            if not selected.issubset(valid_choices):
                return Response(
                    {"detail": "A selected choice does not belong to this question."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            correct = set(
                question.choices.filter(is_correct=True)
                .values_list("id", flat=True)
            )
            is_correct = selected == correct
            points = question.points if is_correct else 0
            earned_points += points

            answer = QuizAnswer.objects.create(
                attempt=attempt,
                question=question,
                is_correct=is_correct,
                awarded_points=points
            )
            answer.selected_choices.set(selected)

        score = (
            (earned_points / total_points) * 100
            if total_points else 0
        )
        attempt.score = round(score, 2)
        attempt.passed = score >= attempt.quiz.passing_score
        attempt.submitted_at = timezone.now()
        attempt.save(
            update_fields=["score", "passed", "submitted_at"]
        )

        result = QuizAttemptSerializer(attempt).data
        result["answers"] = QuizAnswerReviewSerializer(
            attempt.answers.all(), many=True
        ).data
        return Response(result, status=status.HTTP_200_OK)
