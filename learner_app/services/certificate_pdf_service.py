"""
SmartStudy - Certificate PDF Generation Service
Generates professional, print-ready landscape A4 PDF certificates using ReportLab.
"""
from io import BytesIO
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from django.http import HttpResponse


class CertificatePdfService:
    """Service to create and stream high-quality PDF certificates."""

    @classmethod
    def generate_pdf(cls, certificate, request=None) -> bytes:
        """
        Renders a full-bleed, professional A4 landscape certificate.
        """
        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=landscape(A4))
        w, h = landscape(A4)

        # 1. Background
        c.setFillColor(colors.HexColor('#FCFDFE'))
        c.rect(0, 0, w, h, fill=1, stroke=0)

        # 2. Outer and Inner Decorative Borders
        c.setStrokeColor(colors.HexColor('#1E293B'))
        c.setLineWidth(3)
        c.rect(24, 24, w - 48, h - 48, fill=0, stroke=1)

        c.setStrokeColor(colors.HexColor('#D97706'))
        c.setLineWidth(1)
        c.rect(30, 30, w - 60, h - 60, fill=0, stroke=1)

        # Subtle corner accents
        c.setStrokeColor(colors.HexColor('#D97706'))
        c.setLineWidth(1.5)
        for cx, cy in [(36, 36), (w - 36, 36), (36, h - 36), (w - 36, h - 36)]:
            c.circle(cx, cy, 2.5, fill=1, stroke=1)

        # 3. Header & Academy Branding
        site_name = "SMARTSTUDY"
        try:
            from admin_app.models import PlatformSettings
            settings_obj = PlatformSettings.get_settings()
            if settings_obj and settings_obj.site_name:
                site_name = settings_obj.site_name.upper()
        except Exception:
            pass

        c.setFillColor(colors.HexColor('#0F172A'))
        c.setFont('Helvetica-Bold', 18)
        c.drawCentredString(w / 2.0, h - 75, site_name)

        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica', 8.5)
        c.drawCentredString(w / 2.0, h - 90, "ONLINE LEARNING ACADEMY  ·  OFFICIAL CERTIFICATE OF COMPLETION")

        # Top divider line
        c.setStrokeColor(colors.HexColor('#E2E8F0'))
        c.setLineWidth(0.75)
        c.line(140, h - 105, w - 140, h - 105)

        # 4. Certificate Title
        c.setFillColor(colors.HexColor('#1E1B4B'))
        c.setFont('Helvetica-Bold', 26)
        c.drawCentredString(w / 2.0, h - 150, "CERTIFICATE OF COMPLETION")

        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica', 9.5)
        c.drawCentredString(w / 2.0, h - 175, "THIS IS PROUDLY PRESENTED TO")

        # 5. Recipient Name (with dynamic font sizing for long names)
        learner_name = certificate.learner.get_full_display_name() or certificate.learner.username
        name_font_size = 26
        if len(learner_name) > 30:
            name_font_size = 20
        elif len(learner_name) > 22:
            name_font_size = 23

        c.setFillColor(colors.HexColor('#0F172A'))
        c.setFont('Helvetica-Bold', name_font_size)
        c.drawCentredString(w / 2.0, h - 220, learner_name)

        # Accent underline under recipient
        c.setStrokeColor(colors.HexColor('#D97706'))
        c.setLineWidth(1.5)
        c.line(w / 2.0 - 180, h - 232, w / 2.0 + 180, h - 232)

        # 6. Course & Completion Statement
        c.setFillColor(colors.HexColor('#475569'))
        c.setFont('Helvetica', 11)
        c.drawCentredString(w / 2.0, h - 265, "for successfully completing the curriculum and demonstrating practical proficiency in")

        course_title = certificate.course.title
        course_font_size = 20
        if len(course_title) > 55:
            course_font_size = 15
        elif len(course_title) > 40:
            course_font_size = 17

        c.setFillColor(colors.HexColor('#1E293B'))
        c.setFont('Helvetica-Bold', course_font_size)
        c.drawCentredString(w / 2.0, h - 300, course_title)

        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica-Oblique', 9.5)
        c.drawCentredString(w / 2.0, h - 325, "Demonstrating mastery of all required lessons, exercises, and learning competencies.")

        # 7. Verification URL
        cert_code = certificate.certificate_code
        if request:
            verify_url = f"{request.scheme}://{request.get_host()}/certificates/verify/{cert_code}/"
        else:
            verify_url = f"https://smartstudy.local/certificates/verify/{cert_code}/"

        # 8. Bottom Information Blocks
        # Left Block: Date Issued
        issued_date_str = certificate.issued_at.strftime('%B %d, %Y')
        c.setFillColor(colors.HexColor('#1E293B'))
        c.setFont('Helvetica-Bold', 11)
        c.drawCentredString(180, 160, issued_date_str)
        c.setStrokeColor(colors.HexColor('#CBD5E1'))
        c.setLineWidth(1)
        c.line(90, 150, 270, 150)
        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica', 8)
        c.drawCentredString(180, 135, "DATE OF ISSUANCE")

        # Center Block: Official Seal & ID
        c.setFillColor(colors.HexColor('#FFFBEB'))
        c.setStrokeColor(colors.HexColor('#D97706'))
        c.setLineWidth(1.5)
        c.circle(w / 2.0, 155, 30, fill=1, stroke=1)

        c.setFillColor(colors.HexColor('#B45309'))
        c.setFont('Helvetica-Bold', 7)
        c.drawCentredString(w / 2.0, 166, site_name)
        c.drawCentredString(w / 2.0, 155, "OFFICIAL")
        c.drawCentredString(w / 2.0, 144, "SEAL")

        c.setFillColor(colors.HexColor('#1E293B'))
        c.setFont('Courier-Bold', 9)
        c.drawCentredString(w / 2.0, 105, f"CERTIFICATE NUMBER: {cert_code}")
        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica', 7.5)
        c.drawCentredString(w / 2.0, 90, f"Verify authenticity at: {verify_url}")

        # Right Block: Instructor
        instructor = certificate.course.instructor
        instructor_name = instructor.get_full_display_name() if instructor else "SmartStudy Faculty"
        c.setFillColor(colors.HexColor('#1E293B'))
        c.setFont('Helvetica-Bold', 11)
        c.drawCentredString(w - 180, 160, instructor_name)
        c.setStrokeColor(colors.HexColor('#CBD5E1'))
        c.setLineWidth(1)
        c.line(w - 270, 150, w - 90, 150)
        c.setFillColor(colors.HexColor('#64748B'))
        c.setFont('Helvetica', 8)
        c.drawCentredString(w - 180, 135, "COURSE INSTRUCTOR")

        # 9. Revocation Watermark if revoked
        if certificate.is_revoked:
            c.saveState()
            c.setFont('Helvetica-Bold', 42)
            c.setFillColor(colors.HexColor('#DC2626'), alpha=0.35)
            c.translate(w / 2.0, h / 2.0)
            c.rotate(32)
            c.drawCentredString(0, 0, "REVOKED — VOID AND INVALID")
            c.restoreState()

            # Revocation warning banner
            c.setFillColor(colors.HexColor('#FEF2F2'))
            c.setStrokeColor(colors.HexColor('#DC2626'))
            c.setLineWidth(1)
            c.rect(100, h - 60, w - 200, 24, fill=1, stroke=1)
            c.setFillColor(colors.HexColor('#B91C1C'))
            c.setFont('Helvetica-Bold', 8.5)
            reason_text = f"REVOKED: {certificate.revocation_reason or 'Revoked by platform administrator'}"
            c.drawCentredString(w / 2.0, h - 52, reason_text[:100])

        c.save()
        return buf.getvalue()

    @classmethod
    def get_pdf_response(cls, certificate, request=None, filename=None) -> HttpResponse:
        """
        Returns an HTTP response with PDF attachment headers.
        """
        pdf_bytes = cls.generate_pdf(certificate, request=request)
        if not filename:
            safe_code = certificate.certificate_code.replace(" ", "_")
            filename = f"SmartStudy_Certificate_{safe_code}.pdf"
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response['Content-Length'] = len(pdf_bytes)
        return response
