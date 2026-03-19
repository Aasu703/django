from django.conf import settings
from django.db import models


class Certificate(models.Model):
	student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="certificates", on_delete=models.CASCADE)
	course = models.ForeignKey("courses.Course", related_name="certificates", on_delete=models.CASCADE)
	certificate_no = models.CharField(max_length=64, unique=True)
	pdf_url = models.URLField(blank=True)
	issued_at = models.DateTimeField(auto_now_add=True)
	is_verified = models.BooleanField(default=True)

	class Meta:
		ordering = ["-issued_at"]
		verbose_name = "Certificate"
		verbose_name_plural = "Certificates"

	def __str__(self):
		return self.certificate_no
