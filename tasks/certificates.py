import io

from celery import shared_task
from reportlab.pdfgen import canvas

from certificates.models import Certificate
from progress.models import Enrollment


@shared_task
def generate_certificate_pdf(enrollment_id):
    enrollment = Enrollment.objects.select_related("student", "course").get(id=enrollment_id)
    certificate, _ = Certificate.objects.get_or_create(
        student=enrollment.student,
        course=enrollment.course,
        defaults={"certificate_no": f"CERT-{enrollment.id}-{enrollment.student_id}"},
    )

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(72, 750, "Certificate of Completion")
    p.drawString(72, 720, f"Student: {enrollment.student.full_name}")
    p.drawString(72, 700, f"Course: {enrollment.course.title}")
    p.showPage()
    p.save()

    certificate.pdf_url = certificate.pdf_url or f"https://cdn.example.com/certificates/{certificate.certificate_no}.pdf"
    certificate.save(update_fields=["pdf_url"])
    enrollment.certificate = certificate
    enrollment.save(update_fields=["certificate"])
