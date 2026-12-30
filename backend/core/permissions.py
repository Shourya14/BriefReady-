from typing import Type

from django.db import models
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from .models import AppUser, Chat, Project


class IsOwner(BasePermission):
    """Object-level permission checking that the signed-in user owns the row."""

    def has_object_permission(self, request, view, obj) -> bool:
        owner_id = getattr(obj, "owner_id", None) or getattr(obj, "user_id", None)
        return bool(request.user and request.user.is_authenticated and owner_id == request.user.id)


def get_owned_project_or_404(user: AppUser, project_id) -> Project:
    """Fetch a project strictly scoped to the signed-in owner."""
    try:
        return Project.objects.get(id=project_id, owner=user)
    except (Project.DoesNotExist, ValueError) as exc:
        raise Http404("Project not found.") from exc


def get_owned_chat_or_404(user: AppUser, chat_id) -> Chat:
    """Fetch a chat strictly scoped to the signed-in owner."""
    try:
        return Chat.objects.get(id=chat_id, owner=user)
    except (Chat.DoesNotExist, ValueError) as exc:
        raise Http404("Chat not found.") from exc


def get_owned_object_or_404(
    model: Type[models.Model],
    user: AppUser,
    **lookup,
):
    """Fetch any owner-scoped model row strictly owned by `user`."""
    try:
        return model.objects.get(owner=user, **lookup)
    except (model.DoesNotExist, ValueError) as exc:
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
