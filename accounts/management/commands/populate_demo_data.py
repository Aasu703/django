from decimal import Decimal

from django.core.management.base import BaseCommand

from accounts.models import InstructorProfile, StudentProfile, User
from courses.models import Category, Course, Lesson, Section
from progress.models import Enrollment


class Command(BaseCommand):
    help = "Populate demo data for local development"

    def handle(self, *args, **options):
        instructor, _ = User.objects.get_or_create(
            email="instructor@example.com",
            defaults={"full_name": "Demo Instructor", "role": User.Roles.INSTRUCTOR, "is_verified": True},
        )
        instructor.set_password("Password123!")
        instructor.save(update_fields=["password"])
        InstructorProfile.objects.get_or_create(user=instructor)

        student, _ = User.objects.get_or_create(
            email="student@example.com",
            defaults={"full_name": "Demo Student", "role": User.Roles.STUDENT, "is_verified": True},
        )
        student.set_password("Password123!")
        student.save(update_fields=["password"])
        StudentProfile.objects.get_or_create(user=student)

        category, _ = Category.objects.get_or_create(name="Programming", slug="programming")

        course, _ = Course.objects.get_or_create(
            title="Django for Beginners",
            defaults={
                "description": "Learn Django end-to-end",
                "instructor": instructor,
                "category": category,
                "price": Decimal("49.99"),
            },
        )

        section, _ = Section.objects.get_or_create(course=course, order=1, defaults={"title": "Getting Started"})
        for idx in range(1, 6):
            Lesson.objects.get_or_create(section=section, order=idx, defaults={"title": f"Lesson {idx}"})

        Enrollment.objects.get_or_create(student=student, course=course)

        self.stdout.write(self.style.SUCCESS("Demo data created."))
