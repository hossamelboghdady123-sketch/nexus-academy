from rest_framework import serializers

from .models import (
    Course,
    CourseSection,
    Lesson,
    Enrollment,
    LessonProgress,
    Quiz,
    Question,
    Choice,
    QuizAttempt,
    QuizAnswer,
)


class CourseSerializer(serializers.ModelSerializer):
    instructor_username = serializers.CharField(
        source="instructor.username",
        read_only=True
    )

    class Meta:
        model = Course
        fields = [
            "id",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "instructor",
            "instructor_username",
            "price",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "instructor",
            "created_at",
            "updated_at",
        ]


class CourseSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseSection
        fields = [
            "id",
            "course",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "order",
            "is_published",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = [
            "id",
            "section",
            "title",
            "title_ar",
            "content",
            "content_ar",
            "content_type",
            "video_url",
            "attachment_url",
            "duration_seconds",
            "order",
            "is_preview",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(
        source="course.title",
        read_only=True
    )

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "student",
            "course",
            "course_title",
            "status",
            "enrolled_at",
            "completed_at",
        ]
        read_only_fields = fields


class LessonProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonProgress
        fields = [
            "id",
            "enrollment",
            "lesson",
            "is_completed",
            "last_position_seconds",
            "completed_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "enrollment",
            "completed_at",
            "updated_at",
        ]


# Student-facing serializers: correct answers are never exposed here.

class ChoicePublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text", "text_ar", "order"]


class QuestionPublicSerializer(serializers.ModelSerializer):
    choices = ChoicePublicSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "id",
            "text",
            "text_ar",
            "question_type",
            "points",
            "order",
            "choices",
        ]


class QuizPublicSerializer(serializers.ModelSerializer):
    questions = QuestionPublicSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id",
            "course",
            "section",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "passing_score",
            "time_limit_minutes",
            "max_attempts",
            "questions",
        ]


# Instructor-facing serializers.

class ChoiceManagementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = [
            "id",
            "question",
            "text",
            "text_ar",
            "is_correct",
            "order",
        ]
        read_only_fields = ["id"]


class QuestionManagementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = [
            "id",
            "quiz",
            "text",
            "text_ar",
            "question_type",
            "points",
            "order",
        ]
        read_only_fields = ["id"]


class QuizManagementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = [
            "id",
            "course",
            "section",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "passing_score",
            "time_limit_minutes",
            "max_attempts",
            "is_published",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class QuizAttemptSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(
        source="quiz.title",
        read_only=True
    )

    class Meta:
        model = QuizAttempt
        fields = [
            "id",
            "quiz",
            "quiz_title",
            "student",
            "score",
            "passed",
            "started_at",
            "submitted_at",
        ]
        read_only_fields = fields


class QuizAnswerSubmissionSerializer(serializers.ModelSerializer):
    selected_choice_ids = serializers.PrimaryKeyRelatedField(
        source="selected_choices",
        queryset=Choice.objects.all(),
        many=True,
        write_only=True,
        required=False
    )

    class Meta:
        model = QuizAnswer
        fields = [
            "id",
            "attempt",
            "question",
            "selected_choice_ids",
            "is_correct",
            "awarded_points",
        ]
        read_only_fields = [
            "id",
            "attempt",
            "is_correct",
            "awarded_points",
        ]


class QuizAnswerReviewSerializer(serializers.ModelSerializer):
    selected_choices = ChoicePublicSerializer(many=True, read_only=True)

    class Meta:
        model = QuizAnswer
        fields = [
            "id",
            "question",
            "selected_choices",
            "is_correct",
            "awarded_points",
        ]
        read_only_fields = fields
