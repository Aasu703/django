from decimal import Decimal

from django.utils import timezone

from courses.models import Course
from payments.models import Coupon, Order
from progress.models import Enrollment


def calculate_order_amount(course, coupon=None):
    amount = Decimal("0.00") if course.is_free else (course.discount_price or course.price or Decimal("0.00"))
    if not coupon:
        return amount
    if coupon.discount_type == Coupon.DiscountType.PERCENT:
        amount = amount - (amount * coupon.discount_value / Decimal("100"))
    else:
        amount = amount - coupon.discount_value
    return max(amount, Decimal("0.00"))


def complete_order(order, stripe_charge_id=""):
    order.status = Order.Statuses.COMPLETED
    order.stripe_charge_id = stripe_charge_id
    order.paid_at = timezone.now()
    order.save(update_fields=["status", "stripe_charge_id", "paid_at"])
    Enrollment.objects.get_or_create(student=order.student, course=order.course, defaults={"is_active": True})
    return order
