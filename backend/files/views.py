from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Question, Source
from core.permissions import get_owned_project_or_404

from .services import FileImportError, build_questions_pdf, extract_text_from_uploaded_file


class PdfUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        uploaded_file = request.FILES.get("file")

        try:
            extracted_text, source_type = extract_text_from_uploaded_file(uploaded_file)
        except FileImportError as exc:
            payload = {"detail": exc.message}
            if exc.has_readable_text is not None:
                payload["has_readable_text"] = exc.has_readable_text
            return Response(payload, status=status.HTTP_400_BAD_REQUEST)

        file_name = (uploaded_file.name or "")[:255]
        source = Source.objects.create(
            owner=request.user,
            project=project,
            source_type=source_type,
            title=file_name or "Uploaded file",
            raw_text=extracted_text,
            file_name=file_name,
        )

        return Response(
            {
                "source_id": str(source.id),
                "file_name": source.file_name,
                "source_type": source.source_type,
                "extracted_text": source.raw_text,
                "has_readable_text": True,
                "received_at": source.received_at.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


class QuestionsExportPdfView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        questions = Question.objects.filter(owner=request.user, project=project).order_by(
            "priority", "created_at"
        )
        pdf_bytes = build_questions_pdf(project, questions)

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="briefready-questions.pdf"'
        return response
