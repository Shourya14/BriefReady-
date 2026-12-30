from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import get_owned_project_or_404, stub_response


class PdfUploadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("PDF upload & text extraction", "Shridhar (backend/files)")


class QuestionsExportPdfView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Export questions as PDF", "Shridhar (backend/files)")
