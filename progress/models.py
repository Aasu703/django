from django.conf import settings
from django.db import models


class Enrollment(models.Model):
	student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="enrollments", on_delete=models.CASCADE)
	course = models.ForeignKey("courses.Course", related_name="enrollments", on_delete=models.CASCADE)
	enrolled_at = models.DateTimeField(auto_now_add=True)
	completed_at = models.DateTimeField(null=True, blank=True)
	progress_percent = models.FloatField(default=0)
	is_active = models.BooleanField(default=True)
	last_accessed_at = models.DateTimeField(null=True, blank=True)
	certificate = models.OneToOneField("certificates.Certificate", null=True, blank=True, on_delete=models.SET_NULL, related_name="enrollment")

	class Meta:
		ordering = ["-enrolled_at"]
		unique_together = ("student", "course")
		verbose_name = "Enrollment"
		verbose_name_plural = "Enrollments"

	def __str__(self):
		return f"{self.student.email} -> {self.course.title}"


class LessonProgress(models.Model):
	enrollment = models.ForeignKey(Enrollment, related_name="lesson_progress", on_delete=models.CASCADE)
	lesson = models.ForeignKey("courses.Lesson", related_name="progress_records", on_delete=models.CASCADE)
	is_completed = models.BooleanField(default=False)
	watch_time_seconds = models.PositiveIntegerField(default=0)
	last_watched_position_seconds = models.PositiveIntegerField(default=0)
	completed_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		ordering = ["-id"]
		unique_together = ("enrollment", "lesson")
		verbose_name = "Lesson Progress"
		verbose_name_plural = "Lesson Progress"

	def __str__(self):
		return f"{self.enrollment_id}:{self.lesson_id}"


class CourseCompletion(models.Model):
	enrollment = models.OneToOneField(Enrollment, related_name="completion", on_delete=models.CASCADE)
	completed_at = models.DateTimeField(auto_now_add=True)
	score = models.FloatField(default=100)

	class Meta:
		ordering = ["-completed_at"]
		verbose_name = "Course Completion"
		verbose_name_plural = "Course Completions"

	def __str__(self):
		return f"Completion({self.enrollment_id})"
