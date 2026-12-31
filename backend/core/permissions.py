from typing import Type

from django.db import models
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from .models import (
    AppUser,
    Brief,
    Change,
    Chat,
    Point,
    Project,
    ProjectTask,
    Question,
    Source,
)


class IsOwner(BasePermission):
    """Object-level permission checking that the signed-in user owns the row."""

    def has_object_permission(self, request, view, obj) -> bool:
        owner_id = getattr(obj, "owner_id", None) or getattr(obj, "user_id", None)
        return bool(request.user and request.user.is_authenticated and owner_id == request.user.id)


def get_owned_project_or_404(user: AppUser, project_id) -> Project:
    """Fetch a project strictly scoped to the signed-in owner."""
    try:
        return Project.objects.get(id=project_id, owner=user)
    except (Project.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404("Project not found.") from exc


def get_owned_chat_or_404(user: AppUser, chat_id) -> Chat:
    """Fetch a chat strictly scoped to the signed-in owner."""
    try:
        return Chat.objects.get(id=chat_id, owner=user)
    except (Chat.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404("Chat not found.") from exc


def _get_project_scoped_or_404(
    model: Type[models.Model],
    user: AppUser,
    project: Project,
    obj_id,
    label: str,
):
    try:
        return model.objects.get(id=obj_id, owner=user, project=project)
    except (model.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404(f"{label} not found.") from exc


def get_owned_source_or_404(user: AppUser, project: Project, source_id) -> Source:
    return _get_project_scoped_or_404(Source, user, project, source_id, "Source")


def get_owned_point_or_404(user: AppUser, project: Project, point_id) -> Point:
    return _get_project_scoped_or_404(Point, user, project, point_id, "Point")


def get_owned_question_or_404(user: AppUser, project: Project, question_id) -> Question:
    return _get_project_scoped_or_404(Question, user, project, question_id, "Question")


def get_owned_brief_or_404(user: AppUser, project: Project, brief_id) -> Brief:
    return _get_project_scoped_or_404(Brief, user, project, brief_id, "Brief")


def get_owned_change_or_404(user: AppUser, project: Project, change_id) -> Change:
    return _get_project_scoped_or_404(Change, user, project, change_id, "Change")


def get_owned_task_or_404(user: AppUser, project: Project, task_id) -> ProjectTask:
    return _get_project_scoped_or_404(ProjectTask, user, project, task_id, "ProjectTask")


def get_owned_object_or_404(
    model: Type[models.Model],
    user: AppUser,
    **lookup,
):
    """Fetch any owner-scoped model row strictly owned by `user`."""
    try:
        return model.objects.get(owner=user, **lookup)
    except (model.DoesNotExist, ValueError, TypeError) as exc:
        raise Http404(f"{model.__name__} not found.") from exc


def stub_response(feature: str, owner: str) -> Response:
    """Standard 501 response for skeleton endpoints not built yet."""
    return Response(
        {
            "detail": f"{feature} is not implemented yet. See API.md for the contract.",
            "status": "stub",
            "owner": owner,
        },
        status=status.HTTP_501_NOT_IMPLEMENTED,
    )
