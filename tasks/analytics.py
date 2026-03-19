from celery import shared_task
from django.core.cache import cache
from django.db.models import Avg

from courses.models import Course


@shared_task
def update_course_stats():
    for course in Course.active.all():
        avg = course.reviews.aggregate(avg=Avg("rating")).get("avg") or 0
        cache.set(f"course:{course.id}:avg_rating", float(avg), 60 * 60 * 24)
