from django.contrib import admin

from .models import AttemptAnswer, Choice, Question, Quiz, QuizAttempt

admin.site.register(Choice)
admin.site.register(Question)
admin.site.register(AttemptAnswer)
admin.site.register(QuizAttempt)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
	list_display = ("title", "pass_percentage", "max_attempts", "shuffle_questions")
