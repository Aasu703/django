import factory
from django.utils import timezone

from accounts.models import StudentProfile, User
from courses.models import Category, Course
from payments.models import Order
from progress.models import Enrollment
from quizzes.models import Quiz, QuizAttempt


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    full_name = factory.Faker("name")
    role = User.Roles.STUDENT
    is_active = True

    @factory.post_generation
    def set_password(self, create, extracted, **kwargs):
        self.set_password("Password123!")
        if create:
            self.save(update_fields=["password"])
            if self.role == User.Roles.STUDENT:
                StudentProfile.objects.get_or_create(user=self)


class CourseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Course

    title = factory.Sequence(lambda n: f"Course {n}")
    description = factory.Faker("paragraph")
    instructor = factory.SubFactory(UserFactory, role=User.Roles.INSTRUCTOR)
    category = factory.SubFactory("tests.factories.CategoryFactory")
    price = 100
    is_free = False


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Category

    name = factory.Sequence(lambda n: f"Category {n}")
    slug = factory.Sequence(lambda n: f"category-{n}")


class EnrollmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Enrollment

    student = factory.SubFactory(UserFactory)
    course = factory.SubFactory(CourseFactory)
    progress_percent = 0
    is_active = True


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Order

    student = factory.SubFactory(UserFactory)
    course = factory.SubFactory(CourseFactory)
    amount = 100
    status = Order.Statuses.PENDING
    created_at = factory.LazyFunction(timezone.now)


class QuizAttemptFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = QuizAttempt

    student = factory.SubFactory(UserFactory)
    quiz = factory.SubFactory("tests.factories.QuizFactory")
    attempt_number = 1


class QuizFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Quiz

    lesson = factory.SubFactory("tests.factories.LessonFactory")
    title = factory.Sequence(lambda n: f"Quiz {n}")


class SectionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = __import__("courses.models", fromlist=["Section"]).Section

    course = factory.SubFactory(CourseFactory)
    title = factory.Sequence(lambda n: f"Section {n}")
    order = factory.Sequence(lambda n: n + 1)


class LessonFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = __import__("courses.models", fromlist=["Lesson"]).Lesson

    section = factory.SubFactory(SectionFactory)
    title = factory.Sequence(lambda n: f"Lesson {n}")
    order = factory.Sequence(lambda n: n + 1)
