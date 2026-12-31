"""Shared brief-versioning and locking helpers (Owner: Shridhar)."""

from copy import deepcopy

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from .models import AppUser, Brief, Project, ProjectStatus


def create_brief_version(
    owner: AppUser,
    project: Project,
    content: dict,
    *,
    mark_agreed: bool = False,
) -> Brief:
    """Create the next brief version safely by locking the Project row."""
    with transaction.atomic():
        locked_project = Project.objects.select_for_update().get(id=project.id, owner=owner)
        max_version = (
            Brief.objects.filter(project=locked_project).aggregate(Max("version"))["version__max"]
            or 0
        )
        now = timezone.now() if mark_agreed else None
        brief = Brief.objects.create(
            owner=owner,
            project=locked_project,
            version=max_version + 1,
            content=deepcopy(content),
            is_agreed=mark_agreed,
            agreed_at=now,
        )
        if mark_agreed and locked_project.status != ProjectStatus.AGREED:
            locked_project.status = ProjectStatus.AGREED
            locked_project.save(update_fields=["status", "updated_at"])
        return brief


def update_draft_brief(brief: Brief, content: dict) -> Brief:
    """Update a brief only if it has not been agreed/locked."""
    if brief.is_agreed:
        raise ValidationError("Agreed brief versions are locked and cannot be edited.")
    brief.content = deepcopy(content)
    brief.save(update_fields=["content", "updated_at"])
    return brief


def agree_brief(brief: Brief) -> Brief:
    """Lock a draft brief as Agreed."""
    with transaction.atomic():
        locked_brief = Brief.objects.select_for_update().get(id=brief.id)
        if locked_brief.is_agreed:
            return locked_brief
        locked_brief.is_agreed = True
        locked_brief.agreed_at = timezone.now()
        locked_brief.save(update_fields=["is_agreed", "agreed_at", "updated_at"])
        Project.objects.filter(id=locked_brief.project_id).update(status=ProjectStatus.AGREED)
        return locked_brief
