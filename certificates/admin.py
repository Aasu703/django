from django.contrib import admin

from .models import Certificate


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
	list_display = ("certificate_no", "student", "course", "issued_at", "is_verified")
	search_fields = ("certificate_no", "student__email", "course__title")
