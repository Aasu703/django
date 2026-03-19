import json
import logging
from datetime import timedelta

import stripe
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from common.permissions import IsAdminUserRole, IsInstructor
from common.responses import api_response
from courses.models import Course, CourseReview, Lesson
from payments.models import Coupon, Order, Transaction
from payments.services import calculate_order_amount, complete_order
from progress.models import Enrollment, LessonProgress
from progress.services.progress import get_course_progress, mark_lesson_complete
from quizzes.services import submit_quiz_attempt
from tasks.email import send_enrollment_confirmation, send_payment_receipt, send_welcome_email

from .serializers import (
	CourseCreateUpdateSerializer,
	CourseDetailSerializer,
	CourseListSerializer,
	CourseReviewSerializer,
	CreateIntentSerializer,
	EnrollmentSerializer,
	LoginSerializer,
	RegisterSerializer,
)

stripe.api_key = settings.STRIPE_SECRET_KEY
payments_logger = logging.getLogger("payments")
User = get_user_model()


class BaseTokenObtainPairView(TokenObtainPairView):
	serializer_class = LoginSerializer

	@method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True))
	def post(self, request, *args, **kwargs):
		response = super().post(request, *args, **kwargs)
		return api_response(data=response.data, message="Login successful", status_code=response.status_code)


class BaseTokenRefreshView(TokenRefreshView):
	@method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True))
	def post(self, request, *args, **kwargs):
		response = super().post(request, *args, **kwargs)
		return api_response(data=response.data, message="Token refreshed", status_code=response.status_code)


class RegisterView(APIView):
	permission_classes = [permissions.AllowAny]

	@method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True))
	def post(self, request):
		serializer = RegisterSerializer(data=request.data)
		if not serializer.is_valid():
			return api_response(False, message="Validation error", errors=serializer.errors, status_code=400)
		user = serializer.save()
		send_welcome_email.delay(user.id)
		return api_response(True, RegisterSerializer(user).data, "Registration successful", status_code=201)


class LogoutView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		refresh_token = request.data.get("refresh")
		if not refresh_token:
			return api_response(False, message="Refresh token required", status_code=400)
		token = RefreshToken(refresh_token)
		token.blacklist()
		return api_response(message="Logout successful")


class PlaceholderAuthView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		return api_response(message="Request accepted")


class CourseViewSet(viewsets.ModelViewSet):
	lookup_field = "slug"
	parser_classes = [JSONParser]

	def get_permissions(self):
		if self.action in ["create"]:
			return [IsAuthenticated(), IsInstructor()]
		if self.action in ["partial_update", "publish", "enroll", "create_review"]:
			return [IsAuthenticated()]
		if self.action in ["destroy"]:
			return [IsAuthenticated(), IsAdminUserRole()]
		return [permissions.AllowAny()]

	def get_queryset(self):
		queryset = Course.active.select_related("instructor", "category").prefetch_related("sections__lessons", "tags")
		search = self.request.query_params.get("search")
		if search:
			queryset = queryset.filter(title__icontains=search)
		category = self.request.query_params.get("category")
		if category:
			queryset = queryset.filter(category__slug=category)
		level = self.request.query_params.get("level")
		if level:
			queryset = queryset.filter(level=level)
		return queryset

	def get_serializer_class(self):
		if self.action == "list":
			return CourseListSerializer
		if self.action in ["create", "partial_update"]:
			return CourseCreateUpdateSerializer
		return CourseDetailSerializer

	def perform_create(self, serializer):
		serializer.save(instructor=self.request.user)

	def list(self, request, *args, **kwargs):
		response = super().list(request, *args, **kwargs)
		return api_response(data=response.data, message="Courses fetched")

	def retrieve(self, request, *args, **kwargs):
		response = super().retrieve(request, *args, **kwargs)
		return api_response(data=response.data, message="Course fetched")

	def create(self, request, *args, **kwargs):
		response = super().create(request, *args, **kwargs)
		return api_response(data=response.data, message="Course created", status_code=response.status_code)

	def partial_update(self, request, *args, **kwargs):
		course = self.get_object()
		if request.user.role == request.user.Roles.INSTRUCTOR and course.instructor_id != request.user.id:
			return api_response(False, message="Permission denied", status_code=403)
		response = super().partial_update(request, *args, **kwargs)
		return api_response(data=response.data, message="Course updated")

	def destroy(self, request, *args, **kwargs):
		course = self.get_object()
		course.is_deleted = True
		course.save(update_fields=["is_deleted"])
		return api_response(message="Course deleted")

	@action(detail=True, methods=["post"])
	def publish(self, request, slug=None):
		course = self.get_object()
		if request.user.role == request.user.Roles.INSTRUCTOR and course.instructor_id != request.user.id:
			return api_response(False, message="Permission denied", status_code=403)
		course.publish()
		return api_response(message="Course published")

	@action(detail=True, methods=["get"], url_path="curriculum")
	def curriculum(self, request, slug=None):
		course = self.get_object()
		data = CourseDetailSerializer(course, context={"request": request}).data
		return api_response(data={"sections": data["sections"]}, message="Curriculum fetched")

	@action(detail=True, methods=["post"], url_path="enroll")
	def enroll(self, request, slug=None):
		course = self.get_object()
		if not course.is_free:
			return api_response(False, message="Only free courses can be enrolled here", status_code=400)
		enrollment, created = Enrollment.objects.get_or_create(student=request.user, course=course)
		if not created:
			return api_response(False, message="Already enrolled", status_code=400)
		send_enrollment_confirmation.delay(enrollment.id)
		return api_response(True, EnrollmentSerializer(enrollment).data, "Enrolled", status_code=201)

	@action(detail=True, methods=["get"], url_path="reviews")
	def list_reviews(self, request, slug=None):
		course = self.get_object()
		reviews = course.reviews.select_related("student")
		return api_response(data=CourseReviewSerializer(reviews, many=True).data, message="Reviews fetched")

	@list_reviews.mapping.post
	def create_review(self, request, slug=None):
		course = self.get_object()
		serializer = CourseReviewSerializer(data=request.data)
		if not serializer.is_valid():
			return api_response(False, message="Validation error", errors=serializer.errors, status_code=400)
		serializer.save(
			course=course,
			student=request.user,
			is_verified_purchase=Enrollment.objects.filter(student=request.user, course=course).exists(),
		)
		return api_response(True, serializer.data, "Review created", status_code=201)


class MyEnrollmentsView(APIView):
	permission_classes = [IsAuthenticated]

	def get(self, request, course_slug=None):
		enrollments = Enrollment.objects.select_related("course").filter(student=request.user)
		if course_slug:
			enrollment = get_object_or_404(enrollments, course__slug=course_slug)
			progress = get_course_progress(request.user, enrollment.course)
			return api_response(data={"enrollment": EnrollmentSerializer(enrollment).data, "progress": progress}, message="Enrollment fetched")
		return api_response(data=EnrollmentSerializer(enrollments, many=True).data, message="Enrollments fetched")


class LessonCompleteView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, lesson_id):
		lesson_progress = mark_lesson_complete(request.user, lesson_id)
		return api_response(data={"lesson_progress_id": lesson_progress.id}, message="Lesson marked complete")


class LessonVideoPositionView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, lesson_id):
		lesson = get_object_or_404(Lesson, id=lesson_id)
		enrollment = get_object_or_404(Enrollment, student=request.user, course=lesson.section.course, is_active=True)
		lp, _ = LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)
		lp.last_watched_position_seconds = int(request.data.get("position", 0))
		lp.watch_time_seconds = max(lp.watch_time_seconds, lp.last_watched_position_seconds)
		lp.save(update_fields=["last_watched_position_seconds", "watch_time_seconds"])
		return api_response(message="Playback position saved")


class CreatePaymentIntentView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request):
		serializer = CreateIntentSerializer(data=request.data)
		if not serializer.is_valid():
			return api_response(False, message="Validation error", errors=serializer.errors, status_code=400)

		course = get_object_or_404(Course, slug=serializer.validated_data["course_slug"], is_deleted=False)
		if Enrollment.objects.filter(student=request.user, course=course, is_active=True).exists():
			return api_response(False, message="Already enrolled", status_code=400)

		coupon = None
		coupon_code = serializer.validated_data.get("coupon_code")
		if coupon_code:
			coupon = Coupon.objects.filter(code=coupon_code, is_active=True).first()
			now = timezone.now()
			if not coupon or coupon.valid_from > now or coupon.valid_until < now:
				return api_response(False, message="Invalid or expired coupon", status_code=400)
			if coupon.uses_count >= coupon.max_uses:
				return api_response(False, message="Coupon usage exceeded", status_code=400)

		amount = calculate_order_amount(course, coupon)
		order = Order.objects.create(student=request.user, course=course, amount=amount, coupon=coupon)

		intent = stripe.PaymentIntent.create(
			amount=int(amount * 100),
			currency=order.currency.lower(),
			metadata={"order_id": order.id, "course_slug": course.slug, "student_id": request.user.id},
		)
		order.stripe_payment_intent_id = intent["id"]
		order.save(update_fields=["stripe_payment_intent_id"])

		payments_logger.info("payment_intent.created order=%s intent=%s", order.id, intent["id"])
		return api_response(
			data={"client_secret": intent["client_secret"], "order_id": order.id},
			message="Payment intent created",
			status_code=201,
		)


class StripeWebhookView(APIView):
	permission_classes = [permissions.AllowAny]

	def post(self, request):
		payload = request.body
		sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
		try:
			event = stripe.Webhook.construct_event(payload=payload, sig_header=sig_header, secret=settings.STRIPE_WEBHOOK_SECRET)
		except Exception as exc:
			return api_response(False, message="Invalid webhook signature", errors={"detail": str(exc)}, status_code=400)

		event_type = event["type"]
		obj = event["data"]["object"]
		intent_id = obj.get("id") or obj.get("payment_intent")

		order = Order.objects.filter(stripe_payment_intent_id=intent_id).first()
		if order:
			Transaction.objects.create(
				order=order,
				event_type=event_type,
				stripe_event_id=event.get("id", ""),
				payload=json.loads(json.dumps(event)),
			)

		if event_type == "payment_intent.succeeded" and order:
			complete_order(order, stripe_charge_id=obj.get("latest_charge", ""))
			if order.coupon:
				order.coupon.uses_count += 1
				order.coupon.save(update_fields=["uses_count"])
			enrollment = Enrollment.objects.filter(student=order.student, course=order.course).first()
			if enrollment:
				send_enrollment_confirmation.delay(enrollment.id)
			send_payment_receipt.delay(order.id)
		elif event_type == "payment_intent.payment_failed" and order:
			order.status = Order.Statuses.FAILED
			order.save(update_fields=["status"])
		elif event_type == "charge.dispute.created":
			payments_logger.warning("charge.dispute.created payload=%s", obj)

		return api_response(message="Webhook processed")


class RefundOrderView(APIView):
	permission_classes = [IsAuthenticated, IsAdminUserRole]

	def post(self, request, order_id):
		order = get_object_or_404(Order, id=order_id)
		stripe.Refund.create(payment_intent=order.stripe_payment_intent_id)
		order.status = Order.Statuses.REFUNDED
		order.save(update_fields=["status"])
		Enrollment.objects.filter(student=order.student, course=order.course).update(is_active=False)
		return api_response(message="Refund processed")


class InstructorCoursesView(APIView):
	permission_classes = [IsAuthenticated, IsInstructor]

	def get(self, request):
		courses = Course.active.filter(instructor=request.user).select_related("category")
		return api_response(data=CourseListSerializer(courses, many=True).data, message="Instructor courses fetched")


class InstructorCourseAnalyticsView(APIView):
	permission_classes = [IsAuthenticated, IsInstructor]

	def get(self, request, slug):
		course = get_object_or_404(Course.active, slug=slug)
		if course.instructor_id != request.user.id:
			return api_response(False, message="Permission denied", status_code=403)

		enrollments = Enrollment.objects.filter(course=course)
		total_students = enrollments.count()
		revenue = course.orders.filter(status=Order.Statuses.COMPLETED).aggregate(total=Sum("amount")).get("total") or 0
		completed = enrollments.filter(progress_percent=100).count()
		completion_rate = round((completed / total_students * 100), 2) if total_students else 0

		now = timezone.now().date()
		revenue_by_month = []
		for i in range(12):
			start = now.replace(day=1) - timedelta(days=30 * i)
			end = start + timedelta(days=30)
			amount = course.orders.filter(
				status=Order.Statuses.COMPLETED,
				paid_at__date__gte=start,
				paid_at__date__lt=end,
			).aggregate(total=Sum("amount")).get("total") or 0
			revenue_by_month.append({"month": start.strftime("%Y-%m"), "revenue": float(amount)})

		lesson_completion_breakdown = (
			LessonProgress.objects.filter(enrollment__course=course, is_completed=True)
			.values("lesson_id")
			.annotate(completed=Count("id"))
		)

		data = {
			"total_students": total_students,
			"revenue": float(revenue),
			"completion_rate": completion_rate,
			"avg_rating": course.avg_rating,
			"lesson_completion_breakdown": list(lesson_completion_breakdown),
			"revenue_by_month": revenue_by_month,
			"top_countries": [],
		}
		return api_response(data=data, message="Analytics fetched")


class InstructorEarningsView(APIView):
	permission_classes = [IsAuthenticated, IsInstructor]

	def get(self, request):
		gross = Order.objects.filter(course__instructor=request.user, status=Order.Statuses.COMPLETED).aggregate(total=Sum("amount")).get("total") or 0
		instructor_share = gross * 0.7
		platform_share = gross * 0.3
		return api_response(
			data={"gross": float(gross), "instructor_share": float(instructor_share), "platform_share": float(platform_share)},
			message="Earnings fetched",
		)


class SubmitQuizAttemptView(APIView):
	permission_classes = [IsAuthenticated]

	def post(self, request, quiz_id):
		answers = request.data.get("answers", {})
		try:
			attempt = submit_quiz_attempt(request.user, quiz_id, answers)
		except ValueError as exc:
			return api_response(False, message=str(exc), status_code=400)

		return api_response(
			data={"attempt_id": attempt.id, "score_percent": attempt.score_percent, "is_passed": attempt.is_passed},
			message="Quiz submitted",
			status_code=201,
		)
