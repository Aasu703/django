from django.conf import settings
from django.db import models


class VideoUpload(models.Model):
	class Statuses(models.TextChoices):
		PENDING = "PENDING", "Pending"
		PROCESSING = "PROCESSING", "Processing"
		READY = "READY", "Ready"
		FAILED = "FAILED", "Failed"

	uploader = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="uploaded_videos", on_delete=models.CASCADE)
	original_file = models.FileField(upload_to="videos/original/")
	title = models.CharField(max_length=255)
	status = models.CharField(max_length=16, choices=Statuses.choices, default=Statuses.PENDING)
	duration_seconds = models.PositiveIntegerField(default=0)
	file_size = models.BigIntegerField(default=0)
	hls_manifest_url = models.URLField(blank=True)
	thumbnail_url = models.URLField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Video Upload"
		verbose_name_plural = "Video Uploads"

	def __str__(self):
		return self.title
