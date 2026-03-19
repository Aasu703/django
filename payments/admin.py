from django.contrib import admin

from .models import Coupon, InstructorPayout, Order, Transaction

admin.site.register(Coupon)
admin.site.register(Transaction)
admin.site.register(InstructorPayout)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
	list_display = ("id", "student", "course", "amount", "status", "created_at")
	list_filter = ("status", "currency")
	search_fields = ("student__email", "course__title", "stripe_payment_intent_id")
