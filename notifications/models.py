from django.conf import settings
from django.db import models


class NotificationLog(models.Model):
	class Channel(models.TextChoices):
		EMAIL = "EMAIL", "Email"
		IN_APP = "IN_APP", "In App"

	class Status(models.TextChoices):
		PENDING = "PENDING", "Pending"
		SENT = "SENT", "Sent"
		FAILED = "FAILED", "Failed"

	user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="notifications", on_delete=models.CASCADE)
	subject = models.CharField(max_length=255)
	body = models.TextField()
	channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.EMAIL)
	status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
	metadata = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	sent_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Notification Log"
		verbose_name_plural = "Notification Logs"

	def __str__(self):
		return f"{self.subject} ({self.user.email})"
