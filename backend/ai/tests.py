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


class ProjectFitViewTests(APITestCase):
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
            completeness_score=60,
        )
        self.other_project = Project.objects.create(
            owner=self.other_user,
            name="Secret Project",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-fit", kwargs={"project_id": self.project.id})
        self.fixed_today = __import__("datetime").date(2026, 12, 31)

    def _create_profile(self, **kwargs):
        from decimal import Decimal
        from core.models import Profile

        defaults = {
            "user": self.user,
            "skills": ["Logo design", "Brand identity"],
            "services": ["Graphic design"],
            "tools": ["Illustrator"],
            "hourly_rate": Decimal("1200.00"),
            "min_project_price": Decimal("5000.00"),
            "currency": "INR",
            "weekly_available_hours": 20,
            "booked_dates": [],
        }
        defaults.update(kwargs)
        return Profile.objects.create(**defaults)

    def _add_confirmed_point(self, category, text, checklist_key=""):
        return Point.objects.create(
            project=self.project,
            owner=self.project.owner,
            category=category,
            label=PointLabel.CONFIRMED,
            text=text,
            quote=text,
            quote_verified=True,
            checklist_key=checklist_key,
        )

    def test_good_fit_returns_accept(self):
        self._create_profile()
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo for cake shop", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "₹10,000", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "2027-01-20", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {"estimated_hours": 6}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["skills"]["status"], "match")
        self.assertEqual(resp.data["budget"]["status"], "ok")
        self.assertEqual(resp.data["deadline"]["status"], "achievable")
        self.assertEqual(resp.data["suggestion"], "accept")

    def test_low_budget_returns_underpriced_and_ask_first(self):
        self._create_profile()
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo for cake shop", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "₹3,000", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "2027-01-20", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {"estimated_hours": 6}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["budget"]["status"], "underpriced")
        self.assertEqual(resp.data["budget"]["difference"], -4200.0)
        self.assertEqual(resp.data["suggestion"], "ask_first")

    def test_tight_deadline_returns_tight(self):
        self._create_profile(weekly_available_hours=14)
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo for cake shop", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "INR 10000", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "2027-01-05", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {"estimated_hours": 10}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["deadline"]["status"], "tight")
        self.assertEqual(resp.data["suggestion"], "ask_first")

    def test_missing_skill_returns_gap_and_consider_declining(self):
        self._create_profile(skills=["Python", "Django"], services=["Backend APIs"], tools=[])
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo for cake shop", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "Rs 10000", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "2027-01-20", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {"estimated_hours": 6}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["skills"]["status"], "gap")
        self.assertEqual(resp.data["suggestion"], "consider_declining")

    def test_no_profile_returns_cannot_assess_and_ask_first(self):
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo for cake shop", "deliverable")
        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["skills"]["status"], "cannot_assess")
        self.assertEqual(resp.data["budget"]["status"], "cannot_assess")
        self.assertEqual(resp.data["deadline"]["status"], "cannot_assess")
        self.assertEqual(resp.data["suggestion"], "ask_first")

    def test_other_users_project_returns_404(self):
        self.client.force_authenticate(user=self.user)
        other_url = reverse("project-fit", kwargs={"project_id": self.other_project.id})
        resp = self.client.post(other_url, {"estimated_hours": 6}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_a4_flyer_covered_by_graphic_design_and_min_price_without_hours(self):
        self._create_profile(skills=[], services=["Graphic design"], tools=[], hourly_rate=None)
        self._add_confirmed_point(PointCategory.DELIVERABLE, "A4 flyer", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "Rs 2000", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "15 January", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["skills"]["status"], "match")
        self.assertEqual(resp.data["budget"]["status"], "underpriced")
        self.assertEqual(resp.data["budget"]["client_budget"], 2000.0)
        self.assertEqual(resp.data["budget"]["expected_min"], 5000.0)
        self.assertEqual(resp.data["deadline"]["due_date"], "2027-01-15")

    def test_budget_range_and_vague_date_return_cannot_assess(self):
        self._create_profile()
        self._add_confirmed_point(PointCategory.DELIVERABLE, "Logo", "deliverable")
        self._add_confirmed_point(PointCategory.BUDGET, "2000-3000 INR", "budget")
        self._add_confirmed_point(PointCategory.DEADLINE, "soon", "deadline")

        self.client.force_authenticate(user=self.user)
        with patch("ai.fit_services.timezone.localdate", return_value=self.fixed_today):
            resp = self.client.post(self.url, {"estimated_hours": 6}, format="json")

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["budget"]["status"], "cannot_assess")
        self.assertEqual(resp.data["deadline"]["status"], "cannot_assess")
        self.assertEqual(resp.data["suggestion"], "ask_first")
