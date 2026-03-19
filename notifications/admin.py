from django.contrib import admin

from .models import NotificationLog


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
	list_display = ("user", "subject", "channel", "status", "created_at")
	list_filter = ("channel", "status")
	search_fields = ("user__email", "subject")
