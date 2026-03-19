from django.core.exceptions import PermissionDenied
from django.utils import timezone

from progress.models import Enrollment


def get_signed_video_url(video, user):
    lesson = video.lessons.select_related("section__course").first()
    if lesson and lesson.is_preview:
        return video.hls_manifest_url

    course = lesson.section.course if lesson else None
    is_enrolled = bool(course and Enrollment.objects.filter(course=course, student=user, is_active=True).exists())
    if not is_enrolled:
        raise PermissionDenied("You must be enrolled to access this video")

    # In production, generate CloudFront signed URLs with private key and expiration.
    expires = int((timezone.now().timestamp()) + 4 * 60 * 60)
    sep = "&" if "?" in video.hls_manifest_url else "?"
    return f"{video.hls_manifest_url}{sep}expires={expires}"
