from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Profile, ProjectType, Source
from core.permissions import get_owned_project_or_404

from .fit_services import FitAnalysisUnavailableError, compute_project_fit
from .promise_services import check_promises_in_draft
from .services import GeminiConfigError, GeminiServiceError, analyze_and_save_project
from .status_services import VALID_TONES, build_status_draft


class AnalyzeRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        data = request.data if isinstance(request.data, dict) else {}

        project_type = data.get("project_type") or project.project_type
        if project_type not in ProjectType.values:
            return Response(
                {"detail": "Invalid project_type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        source = None
        source_id = data.get("source_id")
        if source_id:
            try:
                import uuid
                uuid.UUID(str(source_id))
            except (ValueError, TypeError):
                return Response(
                    {"detail": "Invalid source_id format."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            source = Source.objects.filter(id=source_id, project=project).first()
            if source is None:
                return Response(
                    {"detail": "Source not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        raw_text = data.get("raw_text")
        if raw_text is None and source is not None:
            raw_text = source.raw_text

        if not isinstance(raw_text, str) or not raw_text.strip():
            return Response(
                {"detail": "raw_text is required and cannot be blank."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            score, points, conflicts = analyze_and_save_project(
                project=project,
                user=request.user,
                raw_text=raw_text,
                project_type=project_type,
                source=source,
            )
        except GeminiConfigError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except GeminiServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "project_id": str(project.id),
                "completeness_score": score,
                "points": [
                    {
                        "id": str(pt.id),
                        "category": pt.category,
                        "label": pt.label,
                        "text": pt.text,
                        "quote": pt.quote,
                        "quote_verified": pt.quote_verified,
                        "flagged": pt.flagged,
                        "edited_by": pt.edited_by,
                        "checklist_key": pt.checklist_key,
                    }
                    for pt in points
                ],
                "conflicts": conflicts,
            },
            status=status.HTTP_200_OK,
        )


class ProjectFitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        data = request.data if isinstance(request.data, dict) else {}

        estimated_hours = None
        if "estimated_hours" in data and data["estimated_hours"] is not None:
            try:
                estimated_hours = float(data["estimated_hours"])
            except (TypeError, ValueError):
                return Response(
                    {"detail": "estimated_hours must be a positive number."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if estimated_hours <= 0:
                return Response(
                    {"detail": "estimated_hours must be greater than zero."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        profile = Profile.objects.filter(user=request.user).first()
        try:
            report = compute_project_fit(
                project=project,
                profile=profile,
                estimated_hours=estimated_hours,
            )
        except FitAnalysisUnavailableError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(report, status=status.HTTP_200_OK)


class PromiseCheckView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        data = request.data if isinstance(request.data, dict) else {}

        draft_reply = data.get("draft_reply")
        if not isinstance(draft_reply, str) or not draft_reply.strip():
            return Response(
                {"detail": "draft_reply is required and cannot be blank."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            flags = check_promises_in_draft(project=project, draft_reply=draft_reply)
        except GeminiConfigError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except GeminiServiceError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({"flags": flags}, status=status.HTTP_200_OK)


class StatusDraftView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        project = get_owned_project_or_404(request.user, project_id)
        data = request.data if isinstance(request.data, dict) else {}

        raw_tone = data.get("tone")
        if raw_tone is None:
            tone = "friendly"
        elif not isinstance(raw_tone, str):
            return Response(
                {"detail": "tone must be a string."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        else:
            tone = raw_tone.strip().lower() or "friendly"
            if tone not in VALID_TONES:
                return Response(
                    {"detail": f"Invalid tone. Choose from: {', '.join(VALID_TONES)}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        draft = build_status_draft(project=project, tone=tone)
        return Response(draft, status=status.HTTP_200_OK)
