from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.change_services import compare_message_with_agreed_brief
from ai.services import GeminiConfigError, GeminiServiceError
from core.brief_versions import create_brief_version
from core.models import ApprovalStatus, Brief, Change, Project, ProjectTask, Source, SourceType
from core.permissions import (
    get_owned_brief_or_404,
    get_owned_change_or_404,
    get_owned_project_or_404,
    get_owned_source_or_404,
    get_owned_task_or_404,
)

from .serializers import (
    ChangeApproveSerializer,
    ChangeDetectSerializer,
    ChangeSerializer,
    ChangeUpdateSerializer,
    ProjectTaskSerializer,
    TaskStatusPatchSerializer,
)
from .services import (
    ChangeApprovalError,
    apply_approved_change_to_content,
)


class ChangeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        changes = Change.objects.filter(owner=request.user, project=project).order_by("-created_at")
        return Response(ChangeSerializer(changes, many=True).data)

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)

        # Verify any body IDs belong to this user and project before further validation.
        raw_base_brief_id = request.data.get("base_brief_id")
        raw_source_id = request.data.get("source_id")
        if raw_base_brief_id:
            get_owned_brief_or_404(request.user, project, raw_base_brief_id)
        if raw_source_id:
            get_owned_source_or_404(request.user, project, raw_source_id)

        serializer = ChangeDetectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "base_brief_id" in data:
            base_brief = get_owned_brief_or_404(request.user, project, data["base_brief_id"])
            if not base_brief.is_agreed:
                return Response(
                    {"detail": "Changes can only be checked against an agreed brief."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            base_brief = (
                Brief.objects.filter(owner=request.user, project=project, is_agreed=True)
                .order_by("-version")
                .first()
            )
            if base_brief is None:
                return Response(
                    {"detail": "No agreed brief found for this project yet."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if "source_id" in data:
            source = get_owned_source_or_404(request.user, project, data["source_id"])
            text_to_compare = source.raw_text
            if not text_to_compare.strip():
                return Response(
                    {"detail": "The selected source has no text to compare."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            source = None
            text_to_compare = data["raw_text"]

        # Call Gemini outside any DB transaction/lock; save nothing if it fails.
        try:
            detected = compare_message_with_agreed_brief(
                text_to_compare,
                base_brief.content or {},
            )
        except GeminiConfigError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except GeminiServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        # Defense-in-depth: verify every quote is an exact substring of text_to_compare.
        verified_items = []
        for item in detected:
            quote = (item.get("quote") or "").strip()
            summary = (item.get("summary") or "").strip()
            if not quote or quote not in text_to_compare or not summary:
                return Response(
                    {"detail": "AI change comparison returned an unverified quote."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            verified_items.append(
                {
                    "change_type": item["change_type"],
                    "summary": summary,
                    "quote": quote,
                }
            )

        created_changes = []
        with transaction.atomic():
            if source is None:
                source = Source.objects.create(
                    owner=request.user,
                    project=project,
                    source_type=SourceType.PASTE,
                    title="Change request message",
                    raw_text=text_to_compare,
                )
            for item in verified_items:
                created_changes.append(
                    Change.objects.create(
                        owner=request.user,
                        project=project,
                        base_brief=base_brief,
                        source=source,
                        change_type=item["change_type"],
                        summary=item["summary"],
                        quote=item["quote"],
                    )
                )

        if not created_changes:
            return Response(
                {
                    "changes": [],
                    "is_placeholder": False,
                    "detail": "No changes found compared with the agreed brief.",
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "changes": ChangeSerializer(created_changes, many=True).data,
                "is_placeholder": False,
            },
            status=status.HTTP_201_CREATED,
        )


class ChangeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, project_id, change_id):
        project = get_owned_project_or_404(request.user, project_id)
        change = get_owned_change_or_404(request.user, project, change_id)
        if change.approval_status == ApprovalStatus.APPROVED:
            return Response(
                {"detail": "Approved changes are locked and cannot be edited."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = ChangeUpdateSerializer(change, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ChangeSerializer(change).data)


class ChangeApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id, change_id):
        project = get_owned_project_or_404(request.user, project_id)
        get_owned_change_or_404(request.user, project, change_id)
        serializer = ChangeApproveSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)
        updated_content = serializer.validated_data.get("updated_content")
        target_field = (serializer.validated_data.get("target_field") or "").strip().lower()
        target_index = serializer.validated_data.get("target_index")

        with transaction.atomic():
            # Lock the project row first so concurrent approvals number versions safely.
            locked_project = Project.objects.select_for_update().get(
                id=project.id, owner=request.user
            )
            locked_change = Change.objects.select_for_update().get(
                id=change_id, owner=request.user, project=locked_project
            )

            if locked_change.approval_status == ApprovalStatus.APPROVED:
                return Response(
                    {"detail": "This change has already been approved."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            latest_agreed = (
                Brief.objects.filter(
                    owner=request.user, project=locked_project, is_agreed=True
                )
                .order_by("-version")
                .first()
            )
            if latest_agreed is None:
                return Response(
                    {"detail": "No agreed brief found to build a new version from."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            effective_updated_content = updated_content
            if target_field and effective_updated_content is None:
                effective_updated_content = dict(latest_agreed.content or {})
                current_val = effective_updated_content.get(target_field)
                c_type = (locked_change.change_type or "").lower()
                if isinstance(current_val, list):
                    items = list(current_val)
                    if c_type == "added":
                        items.append(locked_change.summary)
                    elif c_type == "changed":
                        if target_index is not None and 0 <= target_index < len(items):
                            items[target_index] = locked_change.summary
                        else:
                            return Response(
                                {"detail": "Provide a valid 'target_index' to replace one item in the list."},
                                status=status.HTTP_400_BAD_REQUEST,
                            )
                    elif c_type == "removed":
                        if target_index is not None and 0 <= target_index < len(items):
                            del items[target_index]
                        else:
                            return Response(
                                {"detail": "Provide a valid 'target_index' to remove one item from the list."},
                                status=status.HTTP_400_BAD_REQUEST,
                            )
                    effective_updated_content[target_field] = items
                else:
                    effective_updated_content[target_field] = locked_change.summary

            try:
                new_content = apply_approved_change_to_content(
                    latest_agreed.content,
                    locked_change,
                    updated_content=effective_updated_content,
                )
            except ChangeApprovalError as exc:
                return Response(
                    {"detail": str(exc)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            new_brief = create_brief_version(
                request.user,
                locked_project,
                new_content,
                mark_agreed=True,
            )
            locked_change.approval_status = ApprovalStatus.APPROVED
            locked_change.resulting_brief = new_brief
            locked_change.save(update_fields=["approval_status", "resulting_brief", "updated_at"])

        return Response(
            {
                "change": ChangeSerializer(locked_change).data,
                "new_brief_version": new_brief.version,
            }
        )


class ProjectStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        tasks = ProjectTask.objects.filter(owner=request.user, project=project).order_by(
            "created_at"
        )
        return Response(
            {
                "project_id": str(project.id),
                "tasks": ProjectTaskSerializer(tasks, many=True).data,
            }
        )

    def patch(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        serializer = TaskStatusPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if "task_id" in data:
            task = get_owned_task_or_404(request.user, project, data["task_id"])
            task.status = data["status"]
            if "title" in data and data["title"].strip():
                task.title = data["title"].strip()
            task.save(update_fields=["title", "status", "updated_at"])
        else:
            latest_brief = (
                Brief.objects.filter(owner=request.user, project=project)
                .order_by("-version")
                .first()
            )
            task = ProjectTask.objects.create(
                owner=request.user,
                project=project,
                brief=latest_brief,
                title=data["title"].strip(),
                status=data["status"],
            )

        tasks = ProjectTask.objects.filter(owner=request.user, project=project).order_by(
            "created_at"
        )
        return Response(
            {
                "project_id": str(project.id),
                "task": ProjectTaskSerializer(task).data,
                "tasks": ProjectTaskSerializer(tasks, many=True).data,
            }
        )
