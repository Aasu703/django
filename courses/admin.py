from django.contrib import admin

from .models import Category, Course, CourseReview, Lesson, Resource, Section, Tag

admin.site.register(Tag)
admin.site.register(Category)
admin.site.register(Resource)
admin.site.register(Section)
admin.site.register(Lesson)
admin.site.register(CourseReview)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
	list_display = ("title", "instructor", "is_published", "is_free", "is_deleted", "created_at")
	list_filter = ("is_published", "is_free", "is_deleted", "level")
	search_fields = ("title", "instructor__email", "slug")
