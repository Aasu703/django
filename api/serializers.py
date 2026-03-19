from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from courses.models import Course, CourseReview, Lesson, Section
from payments.models import Order
from progress.models import Enrollment
from video.services import get_signed_video_url

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("email", "full_name", "password", "role")

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        if user.role == User.Roles.STUDENT:
            from accounts.models import StudentProfile

            StudentProfile.objects.get_or_create(user=user)
        if user.role == User.Roles.INSTRUCTOR:
            from accounts.models import InstructorProfile

            InstructorProfile.objects.get_or_create(user=user)
        return user


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        return token


class LessonSerializer(serializers.ModelSerializer):
    video_url = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = (
            "id",
            "title",
            "order",
            "lesson_type",
            "content",
            "duration_seconds",
            "is_preview",
            "video_url",
        )

    def get_video_url(self, obj):
        if not obj.video:
            return None
        user = self.context.get("request").user
        if obj.is_preview:
            return obj.video.hls_manifest_url
        if user and user.is_authenticated:
            try:
                return get_signed_video_url(obj.video, user)
            except Exception:
                return None
        return None


class SectionSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Section
        fields = ("id", "title", "order", "lessons")


class CourseListSerializer(serializers.ModelSerializer):
    instructor_name = serializers.CharField(source="instructor.full_name", read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    total_students = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "slug",
            "thumbnail",
            "level",
            "language",
            "price",
            "discount_price",
            "is_free",
            "is_featured",
            "instructor_name",
            "avg_rating",
            "total_students",
        )


class CourseDetailSerializer(serializers.ModelSerializer):
    sections = SectionSerializer(many=True, read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    total_students = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "slug",
            "description",
            "thumbnail",
            "preview_video_url",
            "level",
            "language",
            "price",
            "discount_price",
            "is_published",
            "is_featured",
            "is_free",
            "requirements",
            "outcomes",
            "avg_rating",
            "total_students",
            "sections",
        )


class CourseCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = (
            "title",
            "description",
            "thumbnail",
            "preview_video_url",
            "category",
            "level",
            "language",
            "price",
            "discount_price",
            "is_featured",
            "is_free",
            "requirements",
            "outcomes",
            "tags",
        )


class CourseReviewSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)

    class Meta:
        model = CourseReview
        fields = (
            "id",
            "rating",
            "review_text",
            "helpful_count",
            "created_at",
            "is_verified_purchase",
            "student_name",
        )


class EnrollmentSerializer(serializers.ModelSerializer):
    course_slug = serializers.CharField(source="course.slug", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = (
            "id",
            "course_slug",
            "course_title",
            "progress_percent",
            "enrolled_at",
            "completed_at",
            "is_active",
        )


class CreateIntentSerializer(serializers.Serializer):
    course_slug = serializers.SlugField()
    coupon_code = serializers.CharField(required=False, allow_blank=True)


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = (
            "id",
            "amount",
            "currency",
            "status",
            "stripe_payment_intent_id",
            "created_at",
            "paid_at",
        )
