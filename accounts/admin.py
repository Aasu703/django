from django.contrib import admin

from .models import InstructorProfile, StudentProfile, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
	list_display = ("email", "full_name", "role", "is_active", "is_verified", "is_staff")
	list_filter = ("role", "is_active", "is_verified", "is_staff")
	search_fields = ("email", "full_name")
	ordering = ("-date_joined",)


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
	list_display = ("user", "paypal_email", "revenue_share", "total_earnings")
	search_fields = ("user__email",)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
	list_display = ("user", "timezone", "preferred_language", "xp_points", "streak_count")
	search_fields = ("user__email",)
