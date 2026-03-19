from celery import shared_task

from video.models import VideoUpload


@shared_task
def process_video_upload(video_id):
    video = VideoUpload.objects.get(id=video_id)
    video.status = VideoUpload.Statuses.READY
    video.hls_manifest_url = video.hls_manifest_url or f"https://cdn.example.com/hls/{video.id}/index.m3u8"
    video.thumbnail_url = video.thumbnail_url or f"https://cdn.example.com/hls/{video.id}/thumb.jpg"
    video.save(update_fields=["status", "hls_manifest_url", "thumbnail_url"])


@shared_task
def generate_video_thumbnail(video_id):
    video = VideoUpload.objects.get(id=video_id)
    if not video.thumbnail_url:
        video.thumbnail_url = f"https://cdn.example.com/hls/{video.id}/thumb.jpg"
        video.save(update_fields=["thumbnail_url"])
