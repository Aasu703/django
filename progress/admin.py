from django.contrib import admin

from .models import CourseCompletion, Enrollment, LessonProgress

admin.site.register(CourseCompletion)
admin.site.register(LessonProgress)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
	list_display = ("student", "course", "progress_percent", "is_active", "enrolled_at")
	search_fields = ("student__email", "course__title")
