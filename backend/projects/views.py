from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Chat, Message, Project, Source
from core.permissions import (
    get_owned_chat_or_404,
    get_owned_project_or_404,
    stub_response,
)

from .serializers import (
    AssignProjectSerializer,
    ChatSerializer,
    MessageSerializer,
    ProjectSerializer,
    SourceSerializer,
)


class ProjectListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        projects = Project.objects.filter(owner=request.user).order_by("-updated_at")
        return Response(ProjectSerializer(projects, many=True).data)

    def post(self, request):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save(owner=request.user)
        return Response(ProjectSerializer(project).data, status=status.HTTP_201_CREATED)


class ProjectDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        return Response(ProjectSerializer(project).data)

    def patch(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        serializer = ProjectSerializer(project, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, project_id):
        get_owned_project_or_404(request.user, project_id)
        return stub_response("Delete project and files (Stage 5)", "Shridhar (backend/projects)")


class UnassignedChatListCreateView(APIView):
    """List or create home chats that are not assigned to a project yet."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        chats = Chat.objects.filter(owner=request.user, project__isnull=True).order_by("-updated_at")
        return Response(ChatSerializer(chats, many=True).data)

    def post(self, request):
        serializer = ChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chat = serializer.save(owner=request.user, project=None)
        return Response(ChatSerializer(chat).data, status=status.HTTP_201_CREATED)


class ProjectChatListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        chats = Chat.objects.filter(owner=request.user, project=project).order_by("-updated_at")
        return Response(ChatSerializer(chats, many=True).data)

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        serializer = ChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chat = serializer.save(owner=request.user, project=project)
        return Response(ChatSerializer(chat).data, status=status.HTTP_201_CREATED)


class ChatMessageListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        chat = get_owned_chat_or_404(request.user, chat_id)
        messages = Message.objects.filter(owner=request.user, chat=chat).order_by("created_at")
        return Response(MessageSerializer(messages, many=True).data)

    def post(self, request, chat_id):
        chat = get_owned_chat_or_404(request.user, chat_id)
        serializer = MessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = serializer.save(
            owner=request.user,
            chat=chat,
            project=chat.project,
        )
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class ProjectSourceListCreateView(APIView):
    """Immutable original client messages/sources with source type and date."""

    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        sources = Source.objects.filter(owner=request.user, project=project).order_by("received_at")
        return Response(SourceSerializer(sources, many=True).data)

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        serializer = SourceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        source = serializer.save(owner=request.user, project=project)
        return Response(SourceSerializer(source).data, status=status.HTTP_201_CREATED)


class ChatSuggestProjectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        return stub_response("Suggest project for chat", "Shourya (cross-chat memory)")


class ChatAssignProjectView(APIView):
    """Assign a home chat to a project only after explicit user confirmation."""

    permission_classes = [IsAuthenticated]

    def post(self, request, chat_id):
        chat = get_owned_chat_or_404(request.user, chat_id)
        serializer = AssignProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target_project = get_owned_project_or_404(
            request.user,
            serializer.validated_data["project_id"],
        )

        if chat.project_id is not None and chat.project_id != target_project.id:
            return Response(
                {
                    "detail": (
                        "This chat already belongs to another project. "
                        "Create a new chat to avoid mixing two clients' details."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            chat.project = target_project
            chat.save(update_fields=["project", "updated_at"])
            Message.objects.filter(owner=request.user, chat=chat).update(
                project=target_project
            )

        return Response(ChatSerializer(chat).data)
