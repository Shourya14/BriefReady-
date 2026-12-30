from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import get_owned_project_or_404, stub_response


class ChangeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List changes", "Shridhar (backend/changes)")

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Detect changes", "Shridhar (backend/changes)")


class ChangeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, change_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Update change estimate", "Shridhar (backend/changes)")


class ChangeApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id, change_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Approve change", "Shridhar (backend/changes)")


class ProjectStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Get task status", "Shridhar (backend/changes)")

    def patch(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Update task status", "Shridhar (backend/changes)")
