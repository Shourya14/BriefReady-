from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import get_owned_project_or_404, stub_response


class AnalyzeRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Request analysis & quote gate", "Om (backend/ai)")


class ProjectFitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Project fit report", "Om (backend/ai)")


class PromiseCheckView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Promise checker", "Om (backend/ai)")


class StatusDraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Client status update draft", "Om (backend/ai)")
