from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import (
    get_owned_brief_or_404,
    get_owned_change_or_404,
    get_owned_project_or_404,
    get_owned_source_or_404,
    stub_response,
)


class ChangeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List changes", "Shridhar (backend/changes)")

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        base_brief_id = request.data.get("base_brief_id")
        if base_brief_id:
            get_owned_brief_or_404(request.user, project, base_brief_id)
        source_id = request.data.get("source_id")
        if source_id:
            get_owned_source_or_404(request.user, project, source_id)
        return stub_response("Detect changes", "Shridhar (backend/changes)")


class ChangeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, change_id):
        project = get_owned_project_or_404(request.user, project_id)
        get_owned_change_or_404(request.user, project, change_id)
        return stub_response("Update change estimate", "Shridhar (backend/changes)")


class ChangeApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id, change_id):
        project = get_owned_project_or_404(request.user, project_id)
        get_owned_change_or_404(request.user, project, change_id)
        return stub_response("Approve change", "Shridhar (backend/changes)")


class ProjectStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Get task status", "Shridhar (backend/changes)")

    def patch(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Update task status", "Shridhar (backend/changes)")
