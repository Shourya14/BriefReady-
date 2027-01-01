"""PDF / text import and Questions PDF export helpers (Owner: Shridhar)."""

import io
from pathlib import Path
from xml.sax.saxutils import escape

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from core.models import QuestionPriority, SourceType

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 50

FONT_PATH = Path(__file__).resolve().parent / "fonts" / "NotoSans-Regular.ttf"
FONT_NAME = "BriefReadyNotoSans"


class FileImportError(Exception):
    """Raised when an uploaded file fails validation or cannot be read."""

    def __init__(self, message: str, *, has_readable_text: bool | None = None):
        super().__init__(message)
        self.message = message
        self.has_readable_text = has_readable_text


def _ensure_font_registered() -> TTFont:
    """Register the embedded open-licence Noto Sans font once."""
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))
    return pdfmetrics.getFont(FONT_NAME)


def _sanitize_for_font(text: str, font: TTFont) -> str:
    """Replace characters missing from the embedded font's cmap so ReportLab never crashes."""
    cmap = getattr(getattr(font, "face", None), "charToGlyph", None) or {}
    if not cmap:
        return text

    safe_chars = []
    for ch in text:
        if ch in ("\n", "\r", "\t") or ord(ch) in cmap:
            safe_chars.append(ch)
        else:
            safe_chars.append("?")
    return "".join(safe_chars)


def _safe_paragraph_text(text: str, font: TTFont) -> str:
    """Sanitize unsupported glyphs and XML-escape text before passing to ReportLab."""
    sanitized = _sanitize_for_font(text or "", font)
    return escape(sanitized).replace("\r\n", "\n").replace("\n", "<br/>")


def extract_text_from_uploaded_file(uploaded_file) -> tuple[str, str]:
    """Validate and extract text from a `.pdf` or `.txt` upload.

    Returns `(extracted_text, source_type)`.
    """
    if uploaded_file is None:
        raise FileImportError("No file was uploaded. Please attach a .pdf or .txt file.")

    file_name = (getattr(uploaded_file, "name", "") or "").strip()
    lower_name = file_name.lower()

    if getattr(uploaded_file, "size", 0) == 0:
        raise FileImportError("The uploaded file is empty.")

    if uploaded_file.size > MAX_FILE_SIZE_BYTES:
        raise FileImportError("File is too large. Maximum allowed size is 10 MB.")

    raw_bytes = uploaded_file.read()
    if not raw_bytes:
        raise FileImportError("The uploaded file is empty.")
    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise FileImportError("File is too large. Maximum allowed size is 10 MB.")

    if lower_name.endswith(".txt"):
        if b"\x00" in raw_bytes:
            raise FileImportError("This .txt file appears to be binary or damaged.")
        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise FileImportError(
                "Could not read .txt file as UTF-8 text. Please save as UTF-8 or paste the text."
            ) from exc

        cleaned = text.strip()
        if not cleaned:
            raise FileImportError("The uploaded .txt file has no readable text.")
        return cleaned, SourceType.PASTE

    if lower_name.endswith(".pdf"):
        if not raw_bytes.lstrip().startswith(b"%PDF-"):
            raise FileImportError("Invalid PDF file. Please upload a valid .pdf or .txt file.")

        try:
            reader = PdfReader(io.BytesIO(raw_bytes))
        except PdfReadError as exc:
            raise FileImportError(
                "This PDF appears damaged or unreadable. Please try another file or paste the text."
            ) from exc
        except Exception as exc:
            raise FileImportError(
                "This PDF could not be opened. Please try another file or paste the text."
            ) from exc

        if reader.is_encrypted:
            raise FileImportError(
                "This PDF is password-protected. Please unlock it or paste the text instead."
            )

        try:
            page_count = len(reader.pages)
        except Exception as exc:
            raise FileImportError(
                "This PDF appears damaged or unreadable. Please try another file or paste the text."
            ) from exc

        if page_count == 0:
            raise FileImportError(
                "This PDF has no pages. Please upload a valid PDF or paste the text."
            )
        if page_count > MAX_PDF_PAGES:
            raise FileImportError(
                f"This PDF has {page_count} pages. Maximum allowed is {MAX_PDF_PAGES} pages."
            )

        extracted_parts = []
        try:
            for page in reader.pages:
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    extracted_parts.append(page_text)
        except PdfReadError as exc:
            raise FileImportError(
                "This PDF appears damaged or unreadable. Please try another file or paste the text."
            ) from exc
        except Exception as exc:
            raise FileImportError(
                "Could not read text from this PDF. Please paste the text instead."
            ) from exc

        full_text = "\n\n".join(extracted_parts).strip()
        if not full_text:
            ocr_text = _extract_text_with_gemini_ocr(raw_bytes, "application/pdf")
            if ocr_text:
                return ocr_text, SourceType.PDF
            raise FileImportError(
                "This PDF looks scanned and has no readable text. Please paste the text instead.",
                has_readable_text=False,
            )

        return full_text, SourceType.PDF

    # Word documents (.docx): extract text from word/document.xml using stdlib zipfile
    if lower_name.endswith(".docx"):
        import zipfile
        import xml.etree.ElementTree as ET
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            paragraphs = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    texts = [t.text for t in p.iter() if t.tag.endswith("}t") and t.text]
                    if texts:
                        paragraphs.append("".join(texts))
            doc_text = "\n".join(paragraphs).strip()
            if doc_text:
                return doc_text, SourceType.PASTE
        except Exception:
            pass

    # Common plain-text / markup formats
    text_exts = (".md", ".csv", ".json", ".log", ".eml", ".tsv", ".xml", ".yaml", ".yml", ".html", ".htm")
    if lower_name.endswith(text_exts):
        if b"\x00" not in raw_bytes:
            try:
                cleaned = raw_bytes.decode("utf-8-sig").strip()
                if cleaned:
                    return cleaned, SourceType.PASTE
            except UnicodeDecodeError:
                pass

    # Any image or other file: run Gemini multimodal OCR
    import mimetypes
    guessed_mime, _ = mimetypes.guess_type(file_name)
    mime_type = getattr(uploaded_file, "content_type", None) or guessed_mime or "application/octet-stream"
    if mime_type == "application/octet-stream" and guessed_mime:
        mime_type = guessed_mime

    ocr_text = _extract_text_with_gemini_ocr(raw_bytes, mime_type)
    if ocr_text:
        return ocr_text, SourceType.PASTE

    raise FileImportError(
        f"Could not extract readable text from '{file_name}'. Try a clearer image, PDF, or text file.",
        has_readable_text=False,
    )


def _extract_text_with_gemini_ocr(raw_bytes: bytes, mime_type: str) -> str:
    """Use Gemini multimodal OCR to extract text from images, scanned PDFs, or other files."""
    import os
    from django.conf import settings
    from google import genai
    from google.genai import types as genai_types

    api_key = getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    api_key = api_key.strip()
    if not api_key:
        return ""

    primary = (getattr(settings, "GEMINI_MODEL", "") or os.getenv("GEMINI_MODEL", "") or "gemini-3-flash-preview").strip()
    candidates = list(dict.fromkeys([primary, "gemini-3-flash-preview", "gemini-flash-lite-latest"]))

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=genai_types.HttpOptions(api_version="v1beta", timeout=20000),
        )
    except Exception:
        return ""

    prompt = (
        "Extract ALL visible text accurately from this file/image/document (OCR). "
        "Preserve headings, lists, prices, dates, and client requirements. "
        "Return ONLY the extracted text with no extra commentary."
    )
    for model in candidates:
        try:
            resp = client.models.generate_content(
                model=model,
                contents=[
                    prompt,
                    genai_types.Part.from_bytes(data=raw_bytes, mime_type=mime_type),
                ],
            )
            text = (getattr(resp, "text", None) or "").strip()
            if text:
                return text
        except Exception:
            continue
    return ""


PRIORITY_ORDER = [
    (QuestionPriority.PRICE_DEADLINE, "Price & Deadline"),
    (QuestionPriority.SCOPE, "Scope & Deliverables"),
    (QuestionPriority.STYLE, "Style & Preferences"),
]


def build_questions_pdf(project, questions) -> bytes:
    """Render a project's saved questions into an English PDF using Noto Sans (supports ₹)."""
    font = _ensure_font_registered()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Questions - {project.name}",
    )

    base_styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BRTitle",
        parent=base_styles["Heading1"],
        fontName=FONT_NAME,
        fontSize=16,
        leading=20,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "BRMeta",
        parent=base_styles["Normal"],
        fontName=FONT_NAME,
        fontSize=10,
        leading=14,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "BRSection",
        parent=base_styles["Heading2"],
        fontName=FONT_NAME,
        fontSize=12,
        leading=16,
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BRBody",
        parent=base_styles["Normal"],
        fontName=FONT_NAME,
        fontSize=10.5,
        leading=15,
        spaceAfter=4,
    )

    story = [
        Paragraph(f"Client Questions: {_safe_paragraph_text(project.name, font)}", title_style),
        Paragraph(
            f"Client: {_safe_paragraph_text(project.client_name or 'Not specified', font)}",
            meta_style,
        ),
    ]

    questions_list = list(questions)
    if not questions_list:
        story.append(Paragraph("No saved questions for this project yet.", body_style))
    else:
        grouped = {key: [] for key, _ in PRIORITY_ORDER}
        other = []
        for q in questions_list:
            if q.priority in grouped:
                grouped[q.priority].append(q)
            else:
                other.append(q)

        for key, heading in PRIORITY_ORDER:
            items = grouped[key]
            if not items:
                continue
            story.append(Paragraph(_safe_paragraph_text(heading, font), section_style))
            for idx, q in enumerate(items, start=1):
                q_text = _safe_paragraph_text(q.text, font)
                story.append(Paragraph(f"{idx}. {q_text}", body_style))
                if (q.answer or "").strip():
                    ans = _safe_paragraph_text(q.answer, font)
                    story.append(Paragraph(f"Answer: {ans}", body_style))
            story.append(Spacer(1, 4))

        if other:
            story.append(Paragraph("Other Questions", section_style))
            for idx, q in enumerate(other, start=1):
                story.append(Paragraph(f"{idx}. {_safe_paragraph_text(q.text, font)}", body_style))

    doc.build(story)
    return buffer.getvalue()
