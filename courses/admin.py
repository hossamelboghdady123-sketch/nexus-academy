from django.contrib import admin
from .models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "instructor",
        "price",
        "is_published",
        "created_at",
    )
    list_filter = ("is_published", "created_at")
    search_fields = ("title", "description", "instructor__username")
    list_editable = ("is_published",)
    ordering = ("-created_at",)
