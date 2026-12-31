import io
import uuid

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from rest_framework.test import APIClient

from core.models import AppUser, Project, ProjectType, Question, QuestionPriority, Source


def _make_text_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.showPage()
    c.save()
    return buf.getvalue()


def _make_blank_pdf(pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=595, height=842)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_encrypted_pdf(text: str, password: str = "secret123") -> bytes:
    reader = PdfReader(io.BytesIO(_make_text_pdf(text)))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


class FilesStage4Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya",
        )
        self.user_b = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="rahul@example.com",
            display_name="Rahul",
        )
        self.project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo & <Brand>",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.client.force_authenticate(user=self.user_a)

    def test_upload_selectable_pdf_creates_source(self):
        pdf_bytes = _make_text_pdf("Design a simple, modern logo for my cake shop soon.")
        upload = SimpleUploadedFile("client-brief.pdf", pdf_bytes, content_type="application/pdf")

        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertTrue(body["has_readable_text"])
        self.assertEqual(body["file_name"], "client-brief.pdf")
        self.assertEqual(body["source_type"], "pdf")
        self.assertIn("cake shop", body["extracted_text"])
        self.assertTrue(body["received_at"])

        src = Source.objects.get(id=body["source_id"])
        self.assertEqual(src.project_id, self.project.id)
        self.assertEqual(src.file_name, "client-brief.pdf")

    def test_upload_txt_file_creates_source(self):
        upload = SimpleUploadedFile(
            "whatsapp-notes.txt",
            "Need it by 20 January, PNG is fine.".encode("utf-8"),
            content_type="text/plain",
        )
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertTrue(body["has_readable_text"])
        self.assertEqual(body["file_name"], "whatsapp-notes.txt")
        self.assertEqual(body["source_type"], "paste")
        self.assertEqual(body["extracted_text"], "Need it by 20 January, PNG is fine.")

    def test_scanned_pdf_returns_clear_paste_message(self):
        upload = SimpleUploadedFile("scanned.pdf", _make_blank_pdf(1), content_type="application/pdf")
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.json()["has_readable_text"])
        self.assertIn("paste the text", res.json()["detail"].lower())

    def test_rejects_empty_wrong_type_damaged_encrypted_and_oversized_files(self):
        # Empty file
        empty = SimpleUploadedFile("empty.txt", b"", content_type="text/plain")
        res_empty = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": empty},
            format="multipart",
        )
        self.assertEqual(res_empty.status_code, 400)
        self.assertIn("empty", res_empty.json()["detail"].lower())

        # Wrong file type
        wrong = SimpleUploadedFile("photo.png", b"\x89PNG\r\n\x1a\n", content_type="image/png")
        res_wrong = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": wrong},
            format="multipart",
        )
        self.assertEqual(res_wrong.status_code, 400)
        self.assertIn("unsupported", res_wrong.json()["detail"].lower())

        # Damaged PDF
        damaged = SimpleUploadedFile("broken.pdf", b"%PDF-1.4\nnot-valid-objects", content_type="application/pdf")
        res_damaged = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": damaged},
            format="multipart",
        )
        self.assertEqual(res_damaged.status_code, 400)

        # Password-protected PDF
        locked = SimpleUploadedFile("locked.pdf", _make_encrypted_pdf("Secret text"), content_type="application/pdf")
        res_locked = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": locked},
            format="multipart",
        )
        self.assertEqual(res_locked.status_code, 400)
        self.assertIn("password", res_locked.json()["detail"].lower())

        # Too many pages (> 50)
        too_many_pages = SimpleUploadedFile("huge.pdf", _make_blank_pdf(51), content_type="application/pdf")
        res_pages = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": too_many_pages},
            format="multipart",
        )
        self.assertEqual(res_pages.status_code, 400)
        self.assertIn("50", res_pages.json()["detail"])

        # Too large (> 10 MB)
        oversized = SimpleUploadedFile("big.txt", b"a" * (10 * 1024 * 1024 + 10), content_type="text/plain")
        res_big = self.client.post(
            f"/api/v1/projects/{self.project.id}/files/pdf/",
            {"file": oversized},
            format="multipart",
        )
        self.assertEqual(res_big.status_code, 400)
        self.assertIn("10 mb", res_big.json()["detail"].lower())

    def test_export_questions_pdf_displays_rupee_and_handles_escaping_and_unknown_chars(self):
        Question.objects.create(
            owner=self.user_a,
            project=self.project,
            priority=QuestionPriority.PRICE_DEADLINE,
            text="Is your budget ₹3,000 or ₹5,000? <urgent & important> 🎂",
            answer="Budget is ₹4,000.",
        )
        Question.objects.create(
            owner=self.user_a,
            project=self.project,
            priority=QuestionPriority.SCOPE,
            text="Do you need SVG & PNG formats?",
        )

        res = self.client.get(f"/api/v1/projects/{self.project.id}/questions/export-pdf/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Content-Type"], "application/pdf")
        self.assertIn("briefready-questions.pdf", res["Content-Disposition"])
        self.assertTrue(res.content.startswith(b"%PDF-"))

        reader = PdfReader(io.BytesIO(res.content))
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("₹3,000", pdf_text)
        self.assertIn("₹4,000", pdf_text)
        self.assertIn("<urgent & important>", pdf_text)
        self.assertIn("SVG & PNG", pdf_text)

    def test_user_b_cannot_upload_or_export_another_users_project(self):
        self.client.force_authenticate(user=self.user_b)
        upload = SimpleUploadedFile("note.txt", b"Sneaky text", content_type="text/plain")

        self.assertEqual(
            self.client.post(
                f"/api/v1/projects/{self.project.id}/files/pdf/",
                {"file": upload},
                format="multipart",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/projects/{self.project.id}/questions/export-pdf/").status_code,
            404,
        )
