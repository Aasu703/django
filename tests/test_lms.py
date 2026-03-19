from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework.test import APIClient

from courses.models import Course, Lesson, Section
from payments.models import Order
from payments.models import Coupon
from progress.models import Enrollment
from progress.services.progress import mark_lesson_complete
from quizzes.models import Choice, Question, Quiz
from quizzes.services import submit_quiz_attempt
from tests.factories import CategoryFactory, CourseFactory, EnrollmentFactory, UserFactory
from video.models import VideoUpload
from video.services import get_signed_video_url


@pytest.mark.django_db
def test_enrollment_created_on_payment_webhook(monkeypatch):
    student = UserFactory()
    course = CourseFactory()
    order = Order.objects.create(student=student, course=course, amount=Decimal("20.00"), stripe_payment_intent_id="pi_123")

    def fake_construct_event(payload, sig_header, secret):
        return {
            "id": "evt_1",
            "type": "payment_intent.succeeded",
            "data": {"object": {"id": "pi_123", "latest_charge": "ch_123"}},
        }

    monkeypatch.setattr("stripe.Webhook.construct_event", fake_construct_event)

    client = APIClient()
    response = client.post("/api/v1/payments/webhook/", data="{}", content_type="application/json", HTTP_STRIPE_SIGNATURE="ok")

    assert response.status_code == 200
    assert Enrollment.objects.filter(student=student, course=course).exists()


@pytest.mark.django_db
def test_cannot_enroll_twice_in_same_course():
    user = UserFactory()
    course = CourseFactory(is_free=True)
    Enrollment.objects.create(student=user, course=course)

    client = APIClient()
    client.force_authenticate(user=user)
    response = client.post(f"/api/v1/courses/{course.slug}/enroll/")

    assert response.status_code == 400


@pytest.mark.django_db
def test_progress_percent_recalculated_correctly(monkeypatch):
    user = UserFactory()
    course = CourseFactory()
    section = Section.objects.create(course=course, title="S1", order=1)
    lessons = [Lesson.objects.create(section=section, title=f"L{i}", order=i) for i in range(1, 5)]
    Enrollment.objects.create(student=user, course=course)

    monkeypatch.setattr("tasks.certificates.generate_certificate_pdf.delay", lambda enrollment_id: None)

    mark_lesson_complete(user, lessons[0].id)
    enrollment = Enrollment.objects.get(student=user, course=course)
    assert enrollment.progress_percent == 25.0


@pytest.mark.django_db
def test_coupon_expired_or_max_uses_returns_400():
    user = UserFactory()
    course = CourseFactory()
    expired = Coupon.objects.create(
        code="EXPIRED",
        discount_type=Coupon.DiscountType.PERCENT,
        discount_value=10,
        max_uses=10,
        uses_count=0,
        valid_from=timezone.now() - timedelta(days=10),
        valid_until=timezone.now() - timedelta(days=1),
        is_active=True,
    )
    maxed = Coupon.objects.create(
        code="MAXED",
        discount_type=Coupon.DiscountType.FIXED,
        discount_value=5,
        max_uses=1,
        uses_count=1,
        valid_from=timezone.now() - timedelta(days=1),
        valid_until=timezone.now() + timedelta(days=1),
        is_active=True,
    )

    client = APIClient()
    client.force_authenticate(user=user)

    response_expired = client.post("/api/v1/payments/create-intent/", {"course_slug": course.slug, "coupon_code": expired.code}, format="json")
    response_maxed = client.post("/api/v1/payments/create-intent/", {"course_slug": course.slug, "coupon_code": maxed.code}, format="json")

    assert response_expired.status_code == 400
    assert response_maxed.status_code == 400


@pytest.mark.django_db
def test_instructor_cannot_access_another_instructor_analytics():
    instructor1 = UserFactory(role="INSTRUCTOR")
    instructor2 = UserFactory(role="INSTRUCTOR")
    course = CourseFactory(instructor=instructor1)

    client = APIClient()
    client.force_authenticate(user=instructor2)
    response = client.get(f"/api/v1/instructor/courses/{course.slug}/analytics/")

    assert response.status_code == 403


@pytest.mark.django_db
def test_video_signed_url_requires_enrollment():
    student = UserFactory()
    instructor = UserFactory(role="INSTRUCTOR")
    category = CategoryFactory()
    course = Course.objects.create(
        title="Video Course",
        description="d",
        instructor=instructor,
        category=category,
        price=10,
    )
    section = Section.objects.create(course=course, title="S1", order=1)
    video = VideoUpload.objects.create(uploader=instructor, original_file="videos/original/f.mp4", title="v", hls_manifest_url="https://cdn.test/video.m3u8")
    Lesson.objects.create(section=section, title="L1", order=1, video=video, is_preview=False)

    with pytest.raises(PermissionDenied):
        get_signed_video_url(video, student)


@pytest.mark.django_db
def test_quiz_attempt_limit_and_score():
    student = UserFactory()
    course = CourseFactory()
    section = Section.objects.create(course=course, title="S1", order=1)
    lesson = Lesson.objects.create(section=section, title="Quiz lesson", order=1, lesson_type="QUIZ")
    quiz = Quiz.objects.create(lesson=lesson, title="Quiz", max_attempts=1, pass_percentage=50)
    q1 = Question.objects.create(quiz=quiz, text="2+2?", points=2, order=1)
    c1 = Choice.objects.create(question=q1, text="4", is_correct=True, order=1)
    Choice.objects.create(question=q1, text="5", is_correct=False, order=2)
    Enrollment.objects.create(student=student, course=course)

    attempt = submit_quiz_attempt(student, quiz.id, {str(q1.id): [c1.id]})
    assert attempt.score_percent == 100
    assert attempt.is_passed is True

    with pytest.raises(ValueError):
        submit_quiz_attempt(student, quiz.id, {str(q1.id): [c1.id]})


@pytest.mark.django_db
def test_certificate_generated_only_on_100_completion(monkeypatch):
    called = {"count": 0}

    def fake_delay(enrollment_id):
        called["count"] += 1

    monkeypatch.setattr("tasks.certificates.generate_certificate_pdf.delay", fake_delay)

    user = UserFactory()
    course = CourseFactory()
    section = Section.objects.create(course=course, title="S1", order=1)
    lessons = [Lesson.objects.create(section=section, title=f"L{i}", order=i) for i in range(1, 5)]
    Enrollment.objects.create(student=user, course=course)

    mark_lesson_complete(user, lessons[0].id)
    mark_lesson_complete(user, lessons[1].id)
    mark_lesson_complete(user, lessons[2].id)
    assert called["count"] == 0

    mark_lesson_complete(user, lessons[3].id)
    assert called["count"] == 1
