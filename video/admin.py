from django.contrib import admin

from .models import VideoUpload


@admin.register(VideoUpload)
class VideoUploadAdmin(admin.ModelAdmin):
	list_display = ("title", "uploader", "status", "duration_seconds", "created_at")
	search_fields = ("title", "uploader__email")
	list_filter = ("status",)
