from django.db import transaction
from django.utils import timezone

from progress.services.progress import mark_lesson_complete
from quizzes.models import AttemptAnswer, Choice, Quiz, QuizAttempt


def submit_quiz_attempt(user, quiz_id, answers):
    quiz = Quiz.objects.prefetch_related("questions__choices").get(id=quiz_id)
    current_attempts = QuizAttempt.objects.filter(student=user, quiz=quiz).count()
    if current_attempts >= quiz.max_attempts:
        raise ValueError("Maximum attempts exceeded")

    total_points = 0
    scored_points = 0
    with transaction.atomic():
        attempt = QuizAttempt.objects.create(
            student=user,
            quiz=quiz,
            attempt_number=current_attempts + 1,
        )
        for question in quiz.questions.all():
            total_points += question.points
            selected_ids = answers.get(str(question.id), [])
            selected = list(Choice.objects.filter(id__in=selected_ids, question=question))
            correct_ids = set(question.choices.filter(is_correct=True).values_list("id", flat=True))
            selected_set = {choice.id for choice in selected}
            is_correct = selected_set == correct_ids
            if is_correct:
                scored_points += question.points
            aa = AttemptAnswer.objects.create(attempt=attempt, question=question, is_correct=is_correct)
            aa.selected_choices.set(selected)

        score_percent = (scored_points / total_points * 100) if total_points else 0
        attempt.score_percent = round(score_percent, 2)
        attempt.is_passed = attempt.score_percent >= quiz.pass_percentage
        attempt.submitted_at = timezone.now()
        attempt.time_taken_seconds = int((attempt.submitted_at - attempt.started_at).total_seconds())
        attempt.save(update_fields=["score_percent", "is_passed", "submitted_at", "time_taken_seconds"])

    if attempt.is_passed:
        mark_lesson_complete(user, quiz.lesson_id)

    return attempt
