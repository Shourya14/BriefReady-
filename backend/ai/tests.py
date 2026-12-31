import uuid
from unittest.mock import patch

from django.db import connection
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import AppUser, EditedBy, Point, PointCategory, PointLabel, Project, ProjectType, Source

from .schemas import AnalysisResult, ExtractedPoint
from .services import GeminiServiceError, verify_quote_in_text


class AnalyzeRequestViewTests(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        assert connection.vendor == "sqlite", (
            f"Tests must run against local SQLite, not {connection.vendor}!"
        )

    def setUp(self):
        self.user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya Nair",
        )
        self.other_user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="other@example.com",
            display_name="Other User",
        )
        self.project = Project.objects.create(
            owner=self.user,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.other_project = Project.objects.create(
            owner=self.other_user,
            name="Secret Project",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-analyze", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_whole_word_quote_matching(self):
        self.assertTrue(verify_quote_in_text("logo for my cake shop", "Design a simple, modern logo for my cake shop soon."))
        self.assertFalse(verify_quote_in_text("art", "Let's start the project"))
        self.assertFalse(verify_quote_in_text("cake", "pancake shop"))

    @patch("ai.services.call_gemini_analysis")
    def test_cake_shop_example_real_quotes_and_missing_details(self, mock_gemini):
        mock_gemini.return_value = AnalysisResult(
            points=[
                ExtractedPoint(
                    category="deliverable",
                    label="confirmed",
                    text="Logo for a cake shop",
                    quote="logo for my cake shop",
                    checklist_key="deliverable",
                ),
                ExtractedPoint(
                    category="deadline",
                    label="unclear",
                    text="Deadline is vague ('soon')",
                    quote="soon",
                    checklist_key="deadline",
                ),
                ExtractedPoint(
                    category="context",
                    label="unclear",
                    text="Style is vague ('modern')",
                    quote="modern",
                    checklist_key="style",
                ),
                ExtractedPoint(
                    category="budget",
                    label="missing",
                    text="Budget not mentioned",
                    quote="",
                    checklist_key="budget",
                ),
                ExtractedPoint(
                    category="constraint",
                    label="missing",
                    text="File formats not mentioned",
                    quote="",
                    checklist_key="formats",
                ),
            ],
            conflicts=[],
        )

        resp = self.client.post(
            self.url,
            {
                "raw_text": "Design a simple, modern logo for my cake shop soon",
                "project_type": "graphic_design",
            },
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["project_id"], str(self.project.id))
        self.assertEqual(data["conflicts"], [])
        # 1 confirmed ('deliverable') out of 8 required graphic_design keys = 12%
        self.assertEqual(data["completeness_score"], 12)

        by_key = {p["checklist_key"]: p for p in data["points"]}
        self.assertEqual(by_key["deliverable"]["label"], "confirmed")
        self.assertTrue(by_key["deliverable"]["quote_verified"])
        self.assertFalse(by_key["deliverable"]["flagged"])

        self.assertEqual(by_key["deadline"]["label"], "unclear")
        self.assertTrue(by_key["deadline"]["quote_verified"])
        self.assertTrue(by_key["deadline"]["flagged"])

        self.assertEqual(by_key["budget"]["label"], "missing")
        self.assertEqual(by_key["budget"]["quote"], "")
        self.assertFalse(by_key["budget"]["quote_verified"])

    @patch("ai.services.call_gemini_analysis")
    def test_made_up_quote_is_downgraded_and_cleared(self, mock_gemini):
        mock_gemini.return_value = AnalysisResult(
            points=[
                ExtractedPoint(
                    category="budget",
                    label="confirmed",
                    text="Budget is ₹5,000",
                    quote="budget is 5000",
                    checklist_key="budget",
                ),
            ],
            conflicts=[],
        )

        resp = self.client.post(
            self.url,
            {"raw_text": "Design a simple, modern logo for my cake shop soon"},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        pt = resp.json()["points"][0]
        self.assertEqual(pt["label"], "unclear")
        self.assertEqual(pt["quote"], "")
        self.assertFalse(pt["quote_verified"])
        self.assertTrue(pt["flagged"])
        self.assertEqual(resp.json()["completeness_score"], 0)

    @patch("ai.services.call_gemini_analysis")
    def test_rerun_updates_ai_points_and_preserves_user_edits(self, mock_gemini):
        user_point = Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.BUDGET,
            label=PointLabel.CONFIRMED,
            text="Budget agreed as ₹3,000",
            quote="₹3,000",
            quote_verified=True,
            flagged=False,
            edited_by=EditedBy.USER,
            checklist_key="budget",
        )
        ai_point = Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.UNCLEAR,
            text="Old deliverable text",
            quote="logo",
            quote_verified=True,
            flagged=True,
            edited_by=EditedBy.AI,
            checklist_key="deliverable",
        )

        mock_gemini.return_value = AnalysisResult(
            points=[
                ExtractedPoint(
                    category="deliverable",
                    label="confirmed",
                    text="Logo for cake shop",
                    quote="logo for my cake shop",
                    checklist_key="deliverable",
                ),
                ExtractedPoint(
                    category="budget",
                    label="missing",
                    text="Budget not mentioned",
                    quote="",
                    checklist_key="budget",
                ),
            ],
            conflicts=[],
        )

        resp = self.client.post(
            self.url,
            {"raw_text": "Design a simple, modern logo for my cake shop soon"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # AI point updated in place (same ID), user point untouched and not duplicated
        self.assertEqual(Point.objects.filter(project=self.project).count(), 2)
        ai_point.refresh_from_db()
        self.assertEqual(ai_point.label, PointLabel.CONFIRMED)
        self.assertEqual(ai_point.text, "Logo for cake shop")

        user_point.refresh_from_db()
        self.assertEqual(user_point.label, PointLabel.CONFIRMED)
        self.assertEqual(user_point.edited_by, EditedBy.USER)

    @patch("ai.services.call_gemini_analysis")
    def test_gemini_failure_returns_502(self, mock_gemini):
        mock_gemini.side_effect = GeminiServiceError("AI analysis service is temporarily unavailable.")

        resp = self.client.post(
            self.url,
            {"raw_text": "Design a logo"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("detail", resp.json())

    def test_other_users_project_returns_404(self):
        other_url = reverse("project-analyze", kwargs={"project_id": self.other_project.id})
        resp = self.client.post(
            other_url,
            {"raw_text": "Design a logo"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
