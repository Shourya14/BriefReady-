from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import (
    get_owned_chat_or_404,
    get_owned_project_or_404,
    stub_response,
)


class ProjectListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return stub_response("List projects", "Shridhar (backend/projects)")

    def post(self, request):
        return stub_response("Create project", "Shridhar (backend/projects)")


class ProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Get project", "Shridhar (backend/projects)")

    def patch(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Update project", "Shridhar (backend/projects)")

    def delete(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Delete project", "Shridhar (backend/projects)")


class UnassignedChatListCreateView(APIView):
    """List or create home chats that are not assigned to a project yet."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return stub_response("List unassigned chats", "Shridhar (backend/projects)")

    def post(self, request):
        return stub_response("Create unassigned chat", "Shridhar (backend/projects)")


class ProjectChatListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List project chats", "Shridhar (backend/projects)")

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Create project chat", "Shridhar (backend/projects)")


class ChatMessageListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        return stub_response("List chat messages", "Shridhar (backend/projects)")

    def post(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        return stub_response("Send chat message", "Shridhar (backend/projects)")


class ProjectSourceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("List project sources", "Shridhar (backend/projects)")

    def post(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Add project source", "Shridhar (backend/projects)")


class ChatSuggestProjectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        return stub_response("Suggest project for chat", "Shourya (cross-chat memory)")


class ChatAssignProjectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        return stub_response("Assign chat to project", "Shridhar / Shourya")
