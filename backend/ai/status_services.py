"""Deterministic client status update draft builder (Owner: Om)."""

from __future__ import annotations

from typing import Any

from core.models import Brief, Project, ProjectTask, TaskStatus

VALID_TONES = ("friendly", "formal", "concise")


def _partition_from_task_rows(
    tasks: list[ProjectTask],
) -> tuple[list[str], list[str], list[str], list[str]]:
    done: list[str] = []
    in_progress: list[str] = []
    waiting_for_client: list[str] = []
    not_started: list[str] = []

    for task in tasks:
        title = (task.title or "").strip()
        if not title:
            continue
        if task.status == TaskStatus.DONE:
            done.append(title)
        elif task.status == TaskStatus.IN_PROGRESS:
            in_progress.append(title)
        elif task.status == TaskStatus.WAITING_FOR_CLIENT:
            waiting_for_client.append(title)
        else:
            not_started.append(title)

    return done, in_progress, waiting_for_client, not_started


def _partition_from_agreed_brief(
    project: Project,
) -> tuple[list[str], list[str], list[str], list[str]]:
    agreed_brief = (
        Brief.objects.filter(owner=project.owner, project=project, is_agreed=True)
        .order_by("-version")
        .first()
    )
    if agreed_brief is None or not isinstance(agreed_brief.content, dict):
        return [], [], [], []

    raw_tasks = agreed_brief.content.get("tasks")
    if not isinstance(raw_tasks, list):
        return [], [], [], []

    done: list[str] = []
    in_progress: list[str] = []
    waiting_for_client: list[str] = []
    not_started: list[str] = []

    for item in raw_tasks:
        if isinstance(item, dict):
            title = str(item.get("title") or "").strip()
            raw_status = str(item.get("status") or "").strip()
        elif isinstance(item, str):
            title = item.strip()
            raw_status = ""
        else:
            continue

        if not title:
            continue

        # Missing or unrecognized status counts as not_started, never done.
        if raw_status == TaskStatus.DONE:
            done.append(title)
        elif raw_status == TaskStatus.IN_PROGRESS:
            in_progress.append(title)
        elif raw_status == TaskStatus.WAITING_FOR_CLIENT:
            waiting_for_client.append(title)
        else:
            not_started.append(title)

    return done, in_progress, waiting_for_client, not_started


def _format_greeting(client_name: str, tone: str) -> str:
    clean_name = (client_name or "").strip()
    if tone == "formal":
        return f"Dear {clean_name}," if clean_name else "Hello,"
    return f"Hi {clean_name}," if clean_name else "Hi,"


def _build_draft_message(
    project: Project,
    tone: str,
    done: list[str],
    in_progress: list[str],
    waiting_for_client: list[str],
    not_started: list[str],
) -> str:
    greeting = _format_greeting(project.client_name, tone)
    project_name = (project.name or "the project").strip()

    if not (done or in_progress or waiting_for_client or not_started):
        if tone == "formal":
            return f"{greeting} there is currently no progress update to share yet for {project_name}."
        if tone == "concise":
            return f"{greeting} no progress update to share yet for {project_name}."
        return f"{greeting} there is no progress update to share yet for {project_name}."

    parts: list[str] = []
    if tone == "formal":
        if done:
            parts.append(f"Completed items: {', '.join(done)}.")
        if in_progress:
            parts.append(f"Items currently being worked on: {', '.join(in_progress)}.")
        if waiting_for_client:
            parts.append(f"Items awaiting your response: {', '.join(waiting_for_client)}.")
        if not_started:
            parts.append(f"Items not yet started: {', '.join(not_started)}.")
        return f"{greeting} please find the current status update for {project_name}. {' '.join(parts)}"

    if tone == "concise":
        if done:
            parts.append(f"Done: {', '.join(done)}.")
        if in_progress:
            parts.append(f"Working on: {', '.join(in_progress)}.")
        if waiting_for_client:
            parts.append(f"Waiting on you: {', '.join(waiting_for_client)}.")
        if not_started:
            parts.append(f"Not started: {', '.join(not_started)}.")
        return f"{greeting} {project_name} update — {' '.join(parts)}"

    # Default: friendly
    if done:
        parts.append(f"Completed: {', '.join(done)}.")
    if in_progress:
        parts.append(f"Currently working on: {', '.join(in_progress)}.")
    if waiting_for_client:
        parts.append(f"Waiting for your input on: {', '.join(waiting_for_client)}.")
    if not_started:
        parts.append(f"Not started yet: {', '.join(not_started)}.")
    return f"{greeting} here is an update on {project_name}: {' '.join(parts)}"


def build_status_draft(project: Project, tone: str = "friendly") -> dict[str, Any]:
    """Build done/pending lists and a client status draft strictly from saved tasks."""
    task_rows = list(
        ProjectTask.objects.filter(owner=project.owner, project=project).order_by("created_at")
    )
    if task_rows:
        done, in_progress, waiting_for_client, not_started = _partition_from_task_rows(task_rows)
    else:
        done, in_progress, waiting_for_client, not_started = _partition_from_agreed_brief(project)

    pending = [*in_progress, *waiting_for_client, *not_started]
    draft_message = _build_draft_message(
        project=project,
        tone=tone,
        done=done,
        in_progress=in_progress,
        waiting_for_client=waiting_for_client,
        not_started=not_started,
    )
    return {
        "done": done,
        "pending": pending,
        "draft_message": draft_message,
    }
