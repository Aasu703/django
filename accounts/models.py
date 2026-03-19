from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
	def create_user(self, email, password=None, **extra_fields):
		if not email:
			raise ValueError("Email must be set")
		email = self.normalize_email(email)
		user = self.model(email=email, **extra_fields)
		user.set_password(password)
		user.save(using=self._db)
		return user

	def create_superuser(self, email, password=None, **extra_fields):
		extra_fields.setdefault("role", User.Roles.ADMIN)
		extra_fields.setdefault("is_staff", True)
		extra_fields.setdefault("is_superuser", True)
		extra_fields.setdefault("is_verified", True)

		if extra_fields.get("is_staff") is not True:
			raise ValueError("Superuser must have is_staff=True")
		if extra_fields.get("is_superuser") is not True:
			raise ValueError("Superuser must have is_superuser=True")
		return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
	class Roles(models.TextChoices):
		STUDENT = "STUDENT", "Student"
		INSTRUCTOR = "INSTRUCTOR", "Instructor"
		ADMIN = "ADMIN", "Admin"

	email = models.EmailField(unique=True)
	full_name = models.CharField(max_length=255)
	avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
	bio = models.TextField(blank=True)
	role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.STUDENT)
	date_joined = models.DateTimeField(default=timezone.now)
	is_active = models.BooleanField(default=True)
	is_verified = models.BooleanField(default=False)
	is_staff = models.BooleanField(default=False)

	objects = UserManager()

	USERNAME_FIELD = "email"
	REQUIRED_FIELDS = ["full_name"]

	class Meta:
		ordering = ["-date_joined"]
		verbose_name = "User"
		verbose_name_plural = "Users"

	def __str__(self):
		return f"{self.full_name} <{self.email}>"


class InstructorProfile(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="instructor_profile")
	paypal_email = models.EmailField(blank=True)
	stripe_account_id = models.CharField(max_length=255, blank=True)
	revenue_share = models.DecimalField(max_digits=5, decimal_places=2, default=70.00)
	total_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)

	class Meta:
		ordering = ["id"]
		verbose_name = "Instructor Profile"
		verbose_name_plural = "Instructor Profiles"

	def __str__(self):
		return f"InstructorProfile({self.user.email})"


class StudentProfile(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
	timezone = models.CharField(max_length=64, default="UTC")
	preferred_language = models.CharField(max_length=32, default="en")
	xp_points = models.PositiveIntegerField(default=0)
	streak_count = models.PositiveIntegerField(default=0)
	last_active = models.DateTimeField(null=True, blank=True)

	class Meta:
		ordering = ["id"]
		verbose_name = "Student Profile"
		verbose_name_plural = "Student Profiles"

	def __str__(self):
		return f"StudentProfile({self.user.email})"
