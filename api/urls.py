from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BaseTokenObtainPairView,
    BaseTokenRefreshView,
    CourseViewSet,
    CreatePaymentIntentView,
    InstructorCourseAnalyticsView,
    InstructorCoursesView,
    InstructorEarningsView,
    LessonCompleteView,
    LessonVideoPositionView,
    LogoutView,
    MyEnrollmentsView,
    PlaceholderAuthView,
    RefundOrderView,
    RegisterView,
    StripeWebhookView,
    SubmitQuizAttemptView,
)

router = DefaultRouter()
router.register("courses", CourseViewSet, basename="courses")

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", BaseTokenObtainPairView.as_view(), name="auth-login"),
    path("auth/token/refresh/", BaseTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/verify-email/", PlaceholderAuthView.as_view(), name="auth-verify-email"),
    path("auth/forgot-password/", PlaceholderAuthView.as_view(), name="auth-forgot-password"),
    path("auth/reset-password/", PlaceholderAuthView.as_view(), name="auth-reset-password"),
    path("payments/create-intent/", CreatePaymentIntentView.as_view(), name="payments-create-intent"),
    path("payments/webhook/", StripeWebhookView.as_view(), name="payments-webhook"),
    path("payments/refund/<int:order_id>/", RefundOrderView.as_view(), name="payments-refund"),
    path("my/enrollments/", MyEnrollmentsView.as_view(), name="my-enrollments"),
    path("my/enrollments/<slug:course_slug>/", MyEnrollmentsView.as_view(), name="my-enrollment-detail"),
    path("lessons/<int:lesson_id>/complete/", LessonCompleteView.as_view(), name="lesson-complete"),
    path("lessons/<int:lesson_id>/video-position/", LessonVideoPositionView.as_view(), name="lesson-video-position"),
    path("instructor/courses/", InstructorCoursesView.as_view(), name="instructor-courses"),
    path("instructor/courses/<slug:slug>/analytics/", InstructorCourseAnalyticsView.as_view(), name="instructor-course-analytics"),
    path("instructor/earnings/", InstructorEarningsView.as_view(), name="instructor-earnings"),
    path("quizzes/<int:quiz_id>/submit/", SubmitQuizAttemptView.as_view(), name="quiz-submit"),
    path("", include(router.urls)),
]
