from django.conf import settings
from django.db import models


class Quiz(models.Model):
	lesson = models.OneToOneField("courses.Lesson", related_name="quiz", on_delete=models.CASCADE)
	title = models.CharField(max_length=255)
	pass_percentage = models.FloatField(default=70)
	time_limit_minutes = models.PositiveIntegerField(null=True, blank=True)
	max_attempts = models.PositiveIntegerField(default=3)
	shuffle_questions = models.BooleanField(default=False)

	class Meta:
		ordering = ["id"]
		verbose_name = "Quiz"
		verbose_name_plural = "Quizzes"

	def __str__(self):
		return self.title


class Question(models.Model):
	class QuestionTypes(models.TextChoices):
		MCQ = "MCQ", "Multiple Choice"
		MULTI = "MULTI", "Multiple Select"
		TRUE_FALSE = "TRUE_FALSE", "True/False"

	quiz = models.ForeignKey(Quiz, related_name="questions", on_delete=models.CASCADE)
	text = models.TextField()
	question_type = models.CharField(max_length=20, choices=QuestionTypes.choices, default=QuestionTypes.MCQ)
	explanation = models.TextField(blank=True)
	points = models.PositiveIntegerField(default=1)
	order = models.PositiveIntegerField(default=1)

	class Meta:
		ordering = ["order", "id"]
		verbose_name = "Question"
		verbose_name_plural = "Questions"

	def __str__(self):
		return self.text[:70]


class Choice(models.Model):
	question = models.ForeignKey(Question, related_name="choices", on_delete=models.CASCADE)
	text = models.CharField(max_length=255)
	is_correct = models.BooleanField(default=False)
	order = models.PositiveIntegerField(default=1)

	class Meta:
		ordering = ["order", "id"]
		verbose_name = "Choice"
		verbose_name_plural = "Choices"

	def __str__(self):
		return self.text


class QuizAttempt(models.Model):
	student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="quiz_attempts", on_delete=models.CASCADE)
	quiz = models.ForeignKey(Quiz, related_name="attempts", on_delete=models.CASCADE)
	started_at = models.DateTimeField(auto_now_add=True)
	submitted_at = models.DateTimeField(null=True, blank=True)
	score_percent = models.FloatField(default=0)
	is_passed = models.BooleanField(default=False)
	attempt_number = models.PositiveIntegerField(default=1)
	time_taken_seconds = models.PositiveIntegerField(default=0)

	class Meta:
		ordering = ["-started_at"]
		verbose_name = "Quiz Attempt"
		verbose_name_plural = "Quiz Attempts"

	def __str__(self):
		return f"Attempt {self.attempt_number} {self.quiz.title}"


class AttemptAnswer(models.Model):
	attempt = models.ForeignKey(QuizAttempt, related_name="answers", on_delete=models.CASCADE)
	question = models.ForeignKey(Question, related_name="attempt_answers", on_delete=models.CASCADE)
	selected_choices = models.ManyToManyField(Choice, related_name="attempt_answers", blank=True)
	is_correct = models.BooleanField(default=False)

	class Meta:
		ordering = ["id"]
		verbose_name = "Attempt Answer"
		verbose_name_plural = "Attempt Answers"

	def __str__(self):
		return f"Answer({self.attempt_id}:{self.question_id})"
