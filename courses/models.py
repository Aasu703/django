from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify


class ActiveCourseQuerySet(models.QuerySet):
	def active(self):
		return self.filter(is_deleted=False)


class ActiveCourseManager(models.Manager):
	def get_queryset(self):
		return ActiveCourseQuerySet(self.model, using=self._db).active()


class Tag(models.Model):
	name = models.CharField(max_length=64, unique=True)
	slug = models.SlugField(max_length=80, unique=True)

	class Meta:
		ordering = ["name"]
		verbose_name = "Tag"
		verbose_name_plural = "Tags"

	def __str__(self):
		return self.name


class Category(models.Model):
	name = models.CharField(max_length=120)
	slug = models.SlugField(max_length=140, unique=True)
	icon = models.CharField(max_length=120, blank=True)
	parent = models.ForeignKey("self", null=True, blank=True, related_name="children", on_delete=models.SET_NULL)

	class Meta:
		ordering = ["name"]
		verbose_name = "Category"
		verbose_name_plural = "Categories"

	def __str__(self):
		return self.name


class Resource(models.Model):
	class Types(models.TextChoices):
		PDF = "PDF", "PDF"
		LINK = "LINK", "Link"
		CODE = "CODE", "Code"
		ZIP = "ZIP", "Zip"

	title = models.CharField(max_length=255)
	file = models.FileField(upload_to="resources/")
	resource_type = models.CharField(max_length=20, choices=Types.choices)

	class Meta:
		ordering = ["title"]
		verbose_name = "Resource"
		verbose_name_plural = "Resources"

	def __str__(self):
		return self.title


class Course(models.Model):
	class Levels(models.TextChoices):
		BEGINNER = "BEGINNER", "Beginner"
		INTERMEDIATE = "INTERMEDIATE", "Intermediate"
		ADVANCED = "ADVANCED", "Advanced"

	title = models.CharField(max_length=255)
	slug = models.SlugField(max_length=280, unique=True, blank=True)
	description = models.TextField()
	thumbnail = models.ImageField(upload_to="course_thumbnails/", blank=True, null=True)
	preview_video_url = models.URLField(blank=True)
	instructor = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="courses", on_delete=models.CASCADE)
	category = models.ForeignKey(Category, related_name="courses", on_delete=models.PROTECT)
	level = models.CharField(max_length=20, choices=Levels.choices, default=Levels.BEGINNER)
	language = models.CharField(max_length=32, default="en")
	price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
	discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
	is_published = models.BooleanField(default=False)
	is_featured = models.BooleanField(default=False)
	is_free = models.BooleanField(default=False)
	requirements = models.JSONField(default=list, blank=True)
	outcomes = models.JSONField(default=list, blank=True)
	tags = models.ManyToManyField(Tag, blank=True, related_name="courses")
	is_deleted = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	objects = models.Manager()
	active = ActiveCourseManager()

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Course"
		verbose_name_plural = "Courses"

	def __str__(self):
		return self.title

	def save(self, *args, **kwargs):
		if not self.slug:
			base = slugify(self.title)
			slug = base
			counter = 1
			while Course.objects.filter(slug=slug).exclude(pk=self.pk).exists():
				counter += 1
				slug = f"{base}-{counter}"
			self.slug = slug
		return super().save(*args, **kwargs)

	@property
	def avg_rating(self):
		cache_key = f"course:{self.pk}:avg_rating"
		rating = cache.get(cache_key)
		if rating is None:
			rating = self.reviews.aggregate(avg=models.Avg("rating")).get("avg") or 0
			cache.set(cache_key, rating, 60 * 60)
		return round(float(rating), 2)

	@property
	def total_students(self):
		return self.enrollments.filter(is_active=True).count()

	def publish(self):
		lesson_count = Lesson.objects.filter(section__course=self).count()
		if lesson_count < 5:
			raise ValidationError("A course needs at least 5 lessons before publishing.")
		if not self.thumbnail:
			raise ValidationError("Course thumbnail is required before publishing.")
		if not self.is_free and self.price is None:
			raise ValidationError("Paid courses must have a price.")
		self.is_published = True
		self.save(update_fields=["is_published", "updated_at"])


class Section(models.Model):
	course = models.ForeignKey(Course, related_name="sections", on_delete=models.CASCADE)
	title = models.CharField(max_length=255)
	order = models.PositiveIntegerField()

	class Meta:
		ordering = ["order", "id"]
		unique_together = ("course", "order")
		verbose_name = "Section"
		verbose_name_plural = "Sections"

	def __str__(self):
		return f"{self.course.title}: {self.title}"


class Lesson(models.Model):
	class LessonTypes(models.TextChoices):
		VIDEO = "VIDEO", "Video"
		TEXT = "TEXT", "Text"
		QUIZ = "QUIZ", "Quiz"
		ASSIGNMENT = "ASSIGNMENT", "Assignment"

	section = models.ForeignKey(Section, related_name="lessons", on_delete=models.CASCADE)
	title = models.CharField(max_length=255)
	order = models.PositiveIntegerField()
	lesson_type = models.CharField(max_length=20, choices=LessonTypes.choices, default=LessonTypes.VIDEO)
	content = models.TextField(blank=True)
	video = models.ForeignKey("video.VideoUpload", null=True, blank=True, related_name="lessons", on_delete=models.SET_NULL)
	duration_seconds = models.PositiveIntegerField(default=0)
	is_preview = models.BooleanField(default=False)
	resources = models.ManyToManyField(Resource, blank=True, related_name="lessons")

	class Meta:
		ordering = ["order", "id"]
		unique_together = ("section", "order")
		verbose_name = "Lesson"
		verbose_name_plural = "Lessons"

	def __str__(self):
		return f"{self.section.title}: {self.title}"


class CourseReview(models.Model):
	course = models.ForeignKey(Course, related_name="reviews", on_delete=models.CASCADE)
	student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="course_reviews", on_delete=models.CASCADE)
	rating = models.PositiveSmallIntegerField()
	review_text = models.TextField(blank=True)
	helpful_count = models.PositiveIntegerField(default=0)
	created_at = models.DateTimeField(auto_now_add=True)
	is_verified_purchase = models.BooleanField(default=False)

	class Meta:
		ordering = ["-created_at"]
		unique_together = ("course", "student")
		verbose_name = "Course Review"
		verbose_name_plural = "Course Reviews"

	def __str__(self):
		return f"Review {self.rating}/5 - {self.course.title}"

	def clean(self):
		if self.rating < 1 or self.rating > 5:
			raise ValidationError("Rating must be between 1 and 5.")

	def save(self, *args, **kwargs):
		self.full_clean()
		out = super().save(*args, **kwargs)
		cache.delete(f"course:{self.course_id}:avg_rating")
		return out
