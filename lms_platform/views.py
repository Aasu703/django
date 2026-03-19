from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.shortcuts import render

from accounts.models import User
from courses.models import Course
from payments.models import Order


@staff_member_required
def admin_dashboard(request):
    total_users = User.objects.count()
    total_revenue = Order.objects.filter(status=Order.Statuses.COMPLETED).aggregate(total=Sum("amount")).get("total") or 0
    active_courses = Course.active.filter(is_published=True).count()

    return render(
        request,
        "admin/dashboard.html",
        {
            "total_users": total_users,
            "total_revenue": total_revenue,
            "active_courses": active_courses,
        },
    )
