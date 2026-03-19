from celery import shared_task
from django.core.mail import send_mail

from notifications.models import NotificationLog
from payments.models import Order
from progress.models import Enrollment


@shared_task
def send_welcome_email(user_id):
    from accounts.models import User

    user = User.objects.get(id=user_id)
    send_mail("Welcome to LMS", "Thanks for joining.", None, [user.email])


@shared_task
def send_enrollment_confirmation(enrollment_id):
    enrollment = Enrollment.objects.select_related("student", "course").get(id=enrollment_id)
    send_mail(
        "Enrollment confirmation",
        f"You are enrolled in {enrollment.course.title}",
        None,
        [enrollment.student.email],
    )


@shared_task
def send_course_completion_email(enrollment_id):
    enrollment = Enrollment.objects.select_related("student", "course").get(id=enrollment_id)
    send_mail(
        "Course completed",
        f"Congrats on completing {enrollment.course.title}",
        None,
        [enrollment.student.email],
    )


@shared_task
def send_payment_receipt(order_id):
    order = Order.objects.select_related("student", "course").get(id=order_id)
    send_mail(
        "Payment receipt",
        f"Receipt for order {order.id} - {order.course.title}",
        None,
        [order.student.email],
    )


@shared_task
def send_password_reset_email(user_id, token):
    from accounts.models import User

    user = User.objects.get(id=user_id)
    send_mail("Password reset", f"Use token: {token}", None, [user.email])
    NotificationLog.objects.create(
        user=user,
        subject="Password reset",
        body="Password reset email sent",
        status=NotificationLog.Status.SENT,
    )
