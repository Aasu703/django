from django.db import models, transaction
from django.utils import timezone

from certificates.models import Certificate
from notifications.models import NotificationLog
from progress.models import CourseCompletion, Enrollment, LessonProgress
from tasks.certificates import generate_certificate_pdf


def mark_lesson_complete(user, lesson_id):
    enrollment = Enrollment.objects.select_related("course").get(
        student=user,
        is_active=True,
        course__sections__lessons__id=lesson_id,
    )
    lesson_progress, _ = LessonProgress.objects.get_or_create(
        enrollment=enrollment,
        lesson_id=lesson_id,
        defaults={"is_completed": True, "completed_at": timezone.now()},
    )
    if not lesson_progress.is_completed:
        lesson_progress.is_completed = True
        lesson_progress.completed_at = timezone.now()
        lesson_progress.save(update_fields=["is_completed", "completed_at"])

    total_count = enrollment.course.sections.values_list("lessons__id", flat=True).exclude(lessons__id__isnull=True).count()
    completed_count = LessonProgress.objects.filter(enrollment=enrollment, is_completed=True).count()
    percent = (completed_count / total_count * 100) if total_count else 0
    enrollment.progress_percent = round(percent, 2)

    with transaction.atomic():
        enrollment.save(update_fields=["progress_percent"])
        profile = getattr(user, "student_profile", None)
        if profile:
            profile.xp_points += 10
            profile.last_active = timezone.now()
            profile.save(update_fields=["xp_points", "last_active"])

    if enrollment.progress_percent >= 100 and not enrollment.completed_at:
        enrollment.completed_at = timezone.now()
        enrollment.save(update_fields=["completed_at"])
        CourseCompletion.objects.get_or_create(enrollment=enrollment)
        cert, _ = Certificate.objects.get_or_create(
            student=user,
            course=enrollment.course,
            defaults={"certificate_no": f"CERT-{enrollment.id}-{user.id}"},
        )
        enrollment.certificate = cert
        enrollment.save(update_fields=["certificate"])
        generate_certificate_pdf.delay(enrollment.id)
        NotificationLog.objects.create(
            user=user,
            subject="Course completed",
            body=f"You completed {enrollment.course.title}",
            channel=NotificationLog.Channel.IN_APP,
            status=NotificationLog.Status.SENT,
        )

    return lesson_progress


def get_course_progress(user, course):
    enrollment = Enrollment.objects.get(student=user, course=course, is_active=True)
    lesson_ids = list(course.sections.values_list("lessons__id", flat=True).exclude(lessons__id__isnull=True))
    total_count = len(lesson_ids)
    completed = LessonProgress.objects.filter(enrollment=enrollment, is_completed=True)
    completed_count = completed.count()
    next_incomplete = next((lesson_id for lesson_id in lesson_ids if lesson_id not in set(completed.values_list("lesson_id", flat=True))), None)
    time_spent_total = LessonProgress.objects.filter(enrollment=enrollment).aggregate(total=models.Sum("watch_time_seconds")).get("total") or 0

    return {
        "completed_count": completed_count,
        "total_count": total_count,
        "percent": enrollment.progress_percent,
        "next_incomplete_lesson": next_incomplete,
        "time_spent_total": time_spent_total,
    }
