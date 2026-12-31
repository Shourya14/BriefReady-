import logging
from pathlib import Path

from django.conf import settings
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Brief, Chat, Message, Project, Source
from core.permissions import (
    get_owned_chat_or_404,
    get_owned_project_or_404,
)
from profiles.memory import suggest_project

from .serializers import (
    AssignProjectSerializer,
    ChatSerializer,
    DeleteProjectSerializer,
    MessageSerializer,
    ProjectSerializer,
    SourceSerializer,
    SuggestProjectSerializer,
)

logger = logging.getLogger(__name__)


def _delete_project_files(file_paths: list[str], media_root: Path) -> None:
    """Best-effort cleanup of stored files after DB deletion commits."""
    for raw_path in file_paths:
        try:
            candidate = Path(raw_path)
            if not candidate.is_absolute():
                candidate = media_root / candidate
            resolved = candidate.resolve()
            if resolved != media_root and media_root in resolved.parents:
                if resolved.exists():
                    resolved.unlink()
        except OSError:
            logger.warning("Failed to delete orphaned project file: %s", raw_path, exc_info=True)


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
        project = get_owned_project_or_404(request.user, project_id)
        serializer = DeleteProjectSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)

        media_root = Path(getattr(settings, "MEDIA_ROOT", "") or (settings.BASE_DIR / "media")).resolve()

        with transaction.atomic():
            locked_project = Project.objects.select_for_update().get(
                id=project.id, owner=request.user
            )
            file_paths = list(
                Source.objects.filter(owner=request.user, project=locked_project)
                .exclude(file_path="")
                .values_list("file_path", flat=True)
            )
            locked_project.delete()
            if file_paths:
                transaction.on_commit(lambda: _delete_project_files(file_paths, media_root))

        return Response(status=status.HTTP_204_NO_CONTENT)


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
    """Suggest a matching project for a chat without moving it automatically."""

    permission_classes = [IsAuthenticated]

    def post(self, request, chat_id):
        get_owned_chat_or_404(request.user, chat_id)
        serializer = SuggestProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = serializer.validated_data["message"]

        user_projects = list(Project.objects.filter(owner=request.user).order_by("-updated_at"))
        latest_deliverables_by_project: dict = {}
        for brief in (
            Brief.objects.filter(owner=request.user, project__in=user_projects)
            .order_by("project_id", "-version")
        ):
            if brief.project_id not in latest_deliverables_by_project:
                deliverables = (brief.content or {}).get("deliverables") or []
                latest_deliverables_by_project[brief.project_id] = deliverables

        project_payloads = [
            {
                "id": str(proj.id),
                "name": proj.name,
                "client_name": proj.client_name,
                "project_type": proj.project_type,
                "deliverables": latest_deliverables_by_project.get(proj.id, []),
            }
            for proj in user_projects
        ]

        suggestion = suggest_project(message, project_payloads)
        return Response(suggestion, status=status.HTTP_200_OK)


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
