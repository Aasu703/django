from django.conf import settings
from django.db import models


class Coupon(models.Model):
	class DiscountType(models.TextChoices):
		PERCENT = "PERCENT", "Percent"
		FIXED = "FIXED", "Fixed"

	code = models.CharField(max_length=40, unique=True)
	discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
	discount_value = models.DecimalField(max_digits=10, decimal_places=2)
	max_uses = models.PositiveIntegerField(default=1)
	uses_count = models.PositiveIntegerField(default=0)
	valid_from = models.DateTimeField()
	valid_until = models.DateTimeField()
	is_active = models.BooleanField(default=True)

	class Meta:
		ordering = ["-id"]
		verbose_name = "Coupon"
		verbose_name_plural = "Coupons"

	def __str__(self):
		return self.code


class Order(models.Model):
	class Statuses(models.TextChoices):
		PENDING = "PENDING", "Pending"
		COMPLETED = "COMPLETED", "Completed"
		FAILED = "FAILED", "Failed"
		REFUNDED = "REFUNDED", "Refunded"

	student = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="orders", on_delete=models.CASCADE)
	course = models.ForeignKey("courses.Course", related_name="orders", on_delete=models.CASCADE)
	amount = models.DecimalField(max_digits=10, decimal_places=2)
	currency = models.CharField(max_length=8, default="USD")
	status = models.CharField(max_length=16, choices=Statuses.choices, default=Statuses.PENDING)
	stripe_payment_intent_id = models.CharField(max_length=255, blank=True)
	stripe_charge_id = models.CharField(max_length=255, blank=True)
	coupon = models.ForeignKey(Coupon, null=True, blank=True, related_name="orders", on_delete=models.SET_NULL)
	created_at = models.DateTimeField(auto_now_add=True)
	paid_at = models.DateTimeField(null=True, blank=True)

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Order"
		verbose_name_plural = "Orders"

	def __str__(self):
		return f"Order#{self.pk} {self.student.email}"


class Transaction(models.Model):
	order = models.ForeignKey(Order, related_name="transactions", on_delete=models.CASCADE)
	event_type = models.CharField(max_length=100)
	stripe_event_id = models.CharField(max_length=255, blank=True)
	payload = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Transaction"
		verbose_name_plural = "Transactions"

	def __str__(self):
		return f"{self.event_type} ({self.order_id})"


class InstructorPayout(models.Model):
	instructor = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="payouts", on_delete=models.CASCADE)
	amount = models.DecimalField(max_digits=12, decimal_places=2)
	currency = models.CharField(max_length=8, default="USD")
	stripe_transfer_id = models.CharField(max_length=255, blank=True)
	status = models.CharField(max_length=30, default="PENDING")
	period_start = models.DateField()
	period_end = models.DateField()
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-created_at"]
		verbose_name = "Instructor Payout"
		verbose_name_plural = "Instructor Payouts"

	def __str__(self):
		return f"Payout({self.instructor.email}, {self.amount})"
