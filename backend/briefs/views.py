from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import get_owned_project_or_404, stub_response


class PointListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List points", "Om (backend/briefs)")


class PointDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, point_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Edit point", "Om (backend/briefs)")


class QuestionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List questions", "Om (backend/briefs)")

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Create question", "Om (backend/briefs)")


class QuestionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, question_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Update question/answer", "Om (backend/briefs)")


class BriefListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List briefs", "Om (backend/briefs)")

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Create brief draft", "Om (backend/briefs)")


class BriefDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, brief_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Edit brief draft", "Om (backend/briefs)")


class BriefAgreeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id, brief_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Mark brief as Agreed", "Om (backend/briefs)")
