import uuid
from unittest.mock import patch

from django.db import connection
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import (
    AppUser,
    Brief,
    Change,
    EditedBy,
    Point,
    PointCategory,
    PointLabel,
    Project,
    ProjectTask,
    ProjectType,
    Question,
    QuestionStatus,
    Source,
    TaskStatus,
)

from .conflict_services import detect_request_conflicts
from .schemas import AnalysisResult, ExtractedPoint, PromiseCheckResult, PromiseFlag
from .services import GeminiConfigError, GeminiServiceError, verify_quote_in_text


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


class PromiseCheckViewTests(APITestCase):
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
        self.url = reverse("project-promise-check", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_requires_authentication_and_ownership(self):
        self.client.force_authenticate(user=None)
        unauth_resp = self.client.post(self.url, {"draft_reply": "Hello"}, format="json")
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user)
        other_url = reverse("project-promise-check", kwargs={"project_id": self.other_project.id})
        other_resp = self.client.post(other_url, {"draft_reply": "Hello"}, format="json")
        self.assertEqual(other_resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_blank_draft_reply_returns_400(self):
        resp = self.client.post(self.url, {"draft_reply": "   "}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_conflicting_price_flagged_in_python_even_if_gemini_returns_none(self, mock_gemini):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=True,
            content={"price": "Rs 2000", "deliverables": ["Logo"]},
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "Sure, I can do this for Rs 1500."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        self.assertTrue(any(f["phrase"] == "Rs 1500" for f in flags))

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_conflicting_date_flagged_in_python_even_if_gemini_returns_none(self, mock_gemini):
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.CONFIRMED,
            text="15 January",
            checklist_key="deadline",
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "I will deliver the final files by 10 January."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        self.assertTrue(any(f["phrase"] == "10 January" for f in flags))

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_draft_brief_alone_does_not_make_promise_safe(self, mock_gemini):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=False,
            content={
                "price": "Rs 2000",
                "deadline": "15 January",
                "revisions": "2 revisions",
                "deliverables": ["Logo"],
            },
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "I will deliver by 15 January for Rs 2000 with 2 revisions."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        phrases = {f["phrase"] for f in resp.json()["flags"]}
        self.assertIn("15 January", phrases)
        self.assertIn("Rs 2000", phrases)
        self.assertIn("2 revisions", phrases)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_unverified_gemini_flags_alone_return_error_not_safe(self, mock_gemini):
        mock_gemini.return_value = PromiseCheckResult(
            flags=[
                PromiseFlag(
                    phrase="hallucinated promise not in draft",
                    reason="Not in brief.",
                )
            ]
        )

        resp = self.client.post(
            self.url,
            {"draft_reply": "Thanks for your message, I will review it shortly."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_502_BAD_GATEWAY)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_merges_python_and_verified_ai_flags_without_duplicates(self, mock_gemini):
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What is your budget?",
            category="budget",
            answer="Rs 2000",
            status=QuestionStatus.ANSWERED,
        )
        mock_gemini.return_value = PromiseCheckResult(
            flags=[
                PromiseFlag(phrase="Rs 1500", reason="Conflicts with Rs 2000."),
                PromiseFlag(phrase="menu card", reason="Not listed in agreed deliverables."),
            ]
        )

        resp = self.client.post(
            self.url,
            {"draft_reply": "Sure, I'll include a menu card for Rs 1500."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        phrases = [f["phrase"] for f in flags]
        self.assertEqual(phrases.count("Rs 1500"), 1)
        self.assertIn("menu card", phrases)

    @patch("ai.promise_services.call_gemini_promise_check", side_effect=GeminiServiceError("timeout"))
    def test_gemini_error_returns_502_never_safe(self, _mock_gemini):
        resp = self.client.post(
            self.url,
            {"draft_reply": "I will send the draft tomorrow."},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_502_BAD_GATEWAY)

    @patch("ai.promise_services.call_gemini_promise_check", side_effect=GeminiConfigError("missing key"))
    def test_gemini_config_error_returns_503_never_safe(self, _mock_gemini):
        resp = self.client.post(
            self.url,
            {"draft_reply": "I will send the draft tomorrow."},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)


class StatusDraftViewTests(APITestCase):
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
            client_name="Meera",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.other_project = Project.objects.create(
            owner=self.other_user,
            name="Other Project",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-status-draft", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_users_project_returns_404(self):
        other_url = reverse("project-status-draft", kwargs={"project_id": self.other_project.id})
        resp = self.client.post(other_url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_tasks_separated_into_done_and_pending_with_distinct_wording(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Initial logo concept",
            status=TaskStatus.DONE,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Vector cleanup",
            status=TaskStatus.IN_PROGRESS,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Final colour approval",
            status=TaskStatus.WAITING_FOR_CLIENT,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Social media kit",
            status=TaskStatus.NOT_STARTED,
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], ["Initial logo concept"])
        self.assertEqual(
            data["pending"],
            ["Vector cleanup", "Final colour approval", "Social media kit"],
        )
        msg = data["draft_message"]
        self.assertIn("Hi Meera,", msg)
        self.assertIn("Completed: Initial logo concept.", msg)
        self.assertIn("Currently working on: Vector cleanup.", msg)
        self.assertIn("Waiting for your input on: Final colour approval.", msg)
        self.assertIn("Not started yet: Social media kit.", msg)

    def test_not_started_task_is_never_described_as_in_progress(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Packaging design",
            status=TaskStatus.NOT_STARTED,
        )

        for tone in ("friendly", "formal", "concise"):
            resp = self.client.post(self.url, {"tone": tone}, format="json")
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            msg = resp.json()["draft_message"].lower()
            self.assertIn("packaging design", msg)
            self.assertNotIn("in progress", msg)
            self.assertNotIn("working on", msg)
            self.assertIn("not started", msg.replace("not yet started", "not started"))

    def test_draft_brief_is_ignored_in_fallback(self):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=False,
            content={
                "tasks": [
                    {"title": "Draft-only task", "status": "done"},
                ]
            },
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], [])
        self.assertEqual(data["pending"], [])
        self.assertNotIn("Draft-only task", data["draft_message"])
        self.assertIn("no progress update to share yet", data["draft_message"].lower())

    def test_agreed_brief_fallback_treats_missing_status_as_not_started(self):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=True,
            content={
                "tasks": [
                    {"title": "Logo sketch", "status": "done"},
                    {"title": "Export PNG"},
                    "Brand guidelines",
                ]
            },
        )

        resp = self.client.post(self.url, {}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], ["Logo sketch"])
        self.assertEqual(data["pending"], ["Export PNG", "Brand guidelines"])
        self.assertIn("Not started yet: Export PNG, Brand guidelines.", data["draft_message"])

    def test_ignores_pending_changes_and_open_questions(self):
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What is your budget?",
            status=QuestionStatus.OPEN,
        )
        Change.objects.create(
            owner=self.user,
            project=self.project,
            summary="Add menu card",
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], [])
        self.assertEqual(data["pending"], [])
        self.assertIn("no progress update to share yet", data["draft_message"].lower())

    def test_invalid_tone_returns_400(self):
        resp = self.client.post(self.url, {"tone": "sarcastic"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_works_without_gemini_key(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Initial logo concept",
            status=TaskStatus.DONE,
        )
        with self.settings(GEMINI_API_KEY=""):
            resp = self.client.post(self.url, {"tone": "concise"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()["done"], ["Initial logo concept"])


class RequestConflictDetectionTests(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        assert connection.vendor == "sqlite", (
            f"Tests must run against local SQLite, not {connection.vendor}!"
        )

    def setUp(self):
        import datetime

        self.fixed_today = datetime.date(2026, 12, 31)
        self.user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya Nair",
        )
        self.project = Project.objects.create(
            owner=self.user,
            name="Online Store",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-analyze", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_full_online_store_in_3_days_warns_deadline_risk(self):
        conflicts = detect_request_conflicts(
            "Full online store in 3 days",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in conflicts))

    def test_simple_logo_two_week_deadline_gives_no_warning(self):
        conflicts = detect_request_conflicts(
            "A simple logo with a two-week deadline",
            today=self.fixed_today,
        )
        self.assertEqual(conflicts, [])

    def test_calendar_date_by_3_january_warns_deadline_risk(self):
        conflicts = detect_request_conflicts(
            "Full online store by 3 January",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in conflicts))

    def test_ignores_support_periods_revisions_and_open_24_hours(self):
        self.assertEqual(
            detect_request_conflicts(
                "Full online store with 3 days of support",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Full online store in 3 days of support",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Full online store with 2 days for revisions",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Website for a cafe open 24 hours",
                today=self.fixed_today,
            ),
            [],
        )

    def test_ignores_negated_features_with_static_site(self):
        self.assertEqual(
            detect_request_conflicts(
                "Static website with no login",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Static site without payment",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Static website, don't need a database",
                today=self.fixed_today,
            ),
            [],
        )

    def test_static_word_alone_does_not_conflict(self):
        self.assertEqual(
            detect_request_conflicts(
                "Static graphic banner with login link",
                today=self.fixed_today,
            ),
            [],
        )

    def test_static_site_with_affirmed_login_and_single_vs_multi_page_conflicts(self):
        static_conflicts = detect_request_conflicts(
            "Static website with user login and database",
            today=self.fixed_today,
        )
        self.assertTrue(any("scope conflict" in c.lower() for c in static_conflicts))

        page_conflicts = detect_request_conflicts(
            "Single-page site with multiple pages",
            today=self.fixed_today,
        )
        self.assertTrue(any("single-page" in c.lower() for c in page_conflicts))

    def test_conflicting_deadlines_and_need_it_tomorrow(self):
        multi_deadline = detect_request_conflicts(
            "Online store in 3 days, final delivery in 2 weeks",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in multi_deadline))
        self.assertTrue(any("conflicting deadlines" in c.lower() for c in multi_deadline))

        tomorrow_risk = detect_request_conflicts(
            "Design a flyer, need it tomorrow",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in tomorrow_risk))

    @patch("ai.services.call_gemini_analysis")
    def test_analyze_endpoint_returns_conflicts_list(self, mock_gemini):
        mock_gemini.return_value = AnalysisResult(points=[], conflicts=[])
        resp = self.client.post(
            self.url,
            {"raw_text": "Full online store in 3 days", "project_type": "software"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertIsInstance(data["conflicts"], list)
        self.assertTrue(any("deadline risk" in c.lower() for c in data["conflicts"]))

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


class PromiseCheckViewTests(APITestCase):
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
        self.url = reverse("project-promise-check", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_requires_authentication_and_ownership(self):
        self.client.force_authenticate(user=None)
        unauth_resp = self.client.post(self.url, {"draft_reply": "Hello"}, format="json")
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.user)
        other_url = reverse("project-promise-check", kwargs={"project_id": self.other_project.id})
        other_resp = self.client.post(other_url, {"draft_reply": "Hello"}, format="json")
        self.assertEqual(other_resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_blank_draft_reply_returns_400(self):
        resp = self.client.post(self.url, {"draft_reply": "   "}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_conflicting_price_flagged_in_python_even_if_gemini_returns_none(self, mock_gemini):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=True,
            content={"price": "Rs 2000", "deliverables": ["Logo"]},
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "Sure, I can do this for Rs 1500."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        self.assertTrue(any(f["phrase"] == "Rs 1500" for f in flags))

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_conflicting_date_flagged_in_python_even_if_gemini_returns_none(self, mock_gemini):
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.CONFIRMED,
            text="15 January",
            checklist_key="deadline",
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "I will deliver the final files by 10 January."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        self.assertTrue(any(f["phrase"] == "10 January" for f in flags))

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_draft_brief_alone_does_not_make_promise_safe(self, mock_gemini):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=False,
            content={
                "price": "Rs 2000",
                "deadline": "15 January",
                "revisions": "2 revisions",
                "deliverables": ["Logo"],
            },
        )
        mock_gemini.return_value = PromiseCheckResult(flags=[])

        resp = self.client.post(
            self.url,
            {"draft_reply": "I will deliver by 15 January for Rs 2000 with 2 revisions."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        phrases = {f["phrase"] for f in resp.json()["flags"]}
        self.assertIn("15 January", phrases)
        self.assertIn("Rs 2000", phrases)
        self.assertIn("2 revisions", phrases)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_unverified_gemini_flags_alone_return_error_not_safe(self, mock_gemini):
        mock_gemini.return_value = PromiseCheckResult(
            flags=[
                PromiseFlag(
                    phrase="hallucinated promise not in draft",
                    reason="Not in brief.",
                )
            ]
        )

        resp = self.client.post(
            self.url,
            {"draft_reply": "Thanks for your message, I will review it shortly."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_502_BAD_GATEWAY)

    @patch("ai.promise_services.call_gemini_promise_check")
    def test_merges_python_and_verified_ai_flags_without_duplicates(self, mock_gemini):
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What is your budget?",
            category="budget",
            answer="Rs 2000",
            status=QuestionStatus.ANSWERED,
        )
        mock_gemini.return_value = PromiseCheckResult(
            flags=[
                PromiseFlag(phrase="Rs 1500", reason="Conflicts with Rs 2000."),
                PromiseFlag(phrase="menu card", reason="Not listed in agreed deliverables."),
            ]
        )

        resp = self.client.post(
            self.url,
            {"draft_reply": "Sure, I'll include a menu card for Rs 1500."},
            format="json",
        )

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        flags = resp.json()["flags"]
        phrases = [f["phrase"] for f in flags]
        self.assertEqual(phrases.count("Rs 1500"), 1)
        self.assertIn("menu card", phrases)

    @patch("ai.promise_services.call_gemini_promise_check", side_effect=GeminiServiceError("timeout"))
    def test_gemini_error_returns_502_never_safe(self, _mock_gemini):
        resp = self.client.post(
            self.url,
            {"draft_reply": "I will send the draft tomorrow."},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_502_BAD_GATEWAY)

    @patch("ai.promise_services.call_gemini_promise_check", side_effect=GeminiConfigError("missing key"))
    def test_gemini_config_error_returns_503_never_safe(self, _mock_gemini):
        resp = self.client.post(
            self.url,
            {"draft_reply": "I will send the draft tomorrow."},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)


class StatusDraftViewTests(APITestCase):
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
            client_name="Meera",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.other_project = Project.objects.create(
            owner=self.other_user,
            name="Other Project",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-status-draft", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_users_project_returns_404(self):
        other_url = reverse("project-status-draft", kwargs={"project_id": self.other_project.id})
        resp = self.client.post(other_url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_tasks_separated_into_done_and_pending_with_distinct_wording(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Initial logo concept",
            status=TaskStatus.DONE,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Vector cleanup",
            status=TaskStatus.IN_PROGRESS,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Final colour approval",
            status=TaskStatus.WAITING_FOR_CLIENT,
        )
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Social media kit",
            status=TaskStatus.NOT_STARTED,
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], ["Initial logo concept"])
        self.assertEqual(
            data["pending"],
            ["Vector cleanup", "Final colour approval", "Social media kit"],
        )
        msg = data["draft_message"]
        self.assertIn("Hi Meera,", msg)
        self.assertIn("Completed: Initial logo concept.", msg)
        self.assertIn("Currently working on: Vector cleanup.", msg)
        self.assertIn("Waiting for your input on: Final colour approval.", msg)
        self.assertIn("Not started yet: Social media kit.", msg)

    def test_not_started_task_is_never_described_as_in_progress(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Packaging design",
            status=TaskStatus.NOT_STARTED,
        )

        for tone in ("friendly", "formal", "concise"):
            resp = self.client.post(self.url, {"tone": tone}, format="json")
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            msg = resp.json()["draft_message"].lower()
            self.assertIn("packaging design", msg)
            self.assertNotIn("in progress", msg)
            self.assertNotIn("working on", msg)
            self.assertIn("not started", msg.replace("not yet started", "not started"))

    def test_draft_brief_is_ignored_in_fallback(self):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=False,
            content={
                "tasks": [
                    {"title": "Draft-only task", "status": "done"},
                ]
            },
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], [])
        self.assertEqual(data["pending"], [])
        self.assertNotIn("Draft-only task", data["draft_message"])
        self.assertIn("no progress update to share yet", data["draft_message"].lower())

    def test_agreed_brief_fallback_treats_missing_status_as_not_started(self):
        Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            is_agreed=True,
            content={
                "tasks": [
                    {"title": "Logo sketch", "status": "done"},
                    {"title": "Export PNG"},
                    "Brand guidelines",
                ]
            },
        )

        resp = self.client.post(self.url, {}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], ["Logo sketch"])
        self.assertEqual(data["pending"], ["Export PNG", "Brand guidelines"])
        self.assertIn("Not started yet: Export PNG, Brand guidelines.", data["draft_message"])

    def test_ignores_pending_changes_and_open_questions(self):
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What is your budget?",
            status=QuestionStatus.OPEN,
        )
        Change.objects.create(
            owner=self.user,
            project=self.project,
            summary="Add menu card",
        )

        resp = self.client.post(self.url, {"tone": "friendly"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertEqual(data["done"], [])
        self.assertEqual(data["pending"], [])
        self.assertIn("no progress update to share yet", data["draft_message"].lower())

    def test_invalid_tone_returns_400(self):
        resp = self.client.post(self.url, {"tone": "sarcastic"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_works_without_gemini_key(self):
        ProjectTask.objects.create(
            owner=self.user,
            project=self.project,
            title="Initial logo concept",
            status=TaskStatus.DONE,
        )
        with self.settings(GEMINI_API_KEY=""):
            resp = self.client.post(self.url, {"tone": "concise"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()["done"], ["Initial logo concept"])


class RequestConflictDetectionTests(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        assert connection.vendor == "sqlite", (
            f"Tests must run against local SQLite, not {connection.vendor}!"
        )

    def setUp(self):
        import datetime

        self.fixed_today = datetime.date(2026, 12, 31)
        self.user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya Nair",
        )
        self.project = Project.objects.create(
            owner=self.user,
            name="Online Store",
            project_type=ProjectType.SOFTWARE,
        )
        self.url = reverse("project-analyze", kwargs={"project_id": self.project.id})
        self.client.force_authenticate(user=self.user)

    def test_full_online_store_in_3_days_warns_deadline_risk(self):
        conflicts = detect_request_conflicts(
            "Full online store in 3 days",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in conflicts))

    def test_simple_logo_two_week_deadline_gives_no_warning(self):
        conflicts = detect_request_conflicts(
            "A simple logo with a two-week deadline",
            today=self.fixed_today,
        )
        self.assertEqual(conflicts, [])

    def test_calendar_date_by_3_january_warns_deadline_risk(self):
        conflicts = detect_request_conflicts(
            "Full online store by 3 January",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in conflicts))

    def test_ignores_support_periods_revisions_and_open_24_hours(self):
        self.assertEqual(
            detect_request_conflicts(
                "Full online store with 3 days of support",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Full online store in 3 days of support",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Full online store with 2 days for revisions",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Website for a cafe open 24 hours",
                today=self.fixed_today,
            ),
            [],
        )

    def test_ignores_negated_features_with_static_site(self):
        self.assertEqual(
            detect_request_conflicts(
                "Static website with no login",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Static site without payment",
                today=self.fixed_today,
            ),
            [],
        )
        self.assertEqual(
            detect_request_conflicts(
                "Static website, don't need a database",
                today=self.fixed_today,
            ),
            [],
        )

    def test_static_word_alone_does_not_conflict(self):
        self.assertEqual(
            detect_request_conflicts(
                "Static graphic banner with login link",
                today=self.fixed_today,
            ),
            [],
        )

    def test_static_site_with_affirmed_login_and_single_vs_multi_page_conflicts(self):
        static_conflicts = detect_request_conflicts(
            "Static website with user login and database",
            today=self.fixed_today,
        )
        self.assertTrue(any("scope conflict" in c.lower() for c in static_conflicts))

        page_conflicts = detect_request_conflicts(
            "Single-page site with multiple pages",
            today=self.fixed_today,
        )
        self.assertTrue(any("single-page" in c.lower() for c in page_conflicts))

    def test_conflicting_deadlines_and_need_it_tomorrow(self):
        multi_deadline = detect_request_conflicts(
            "Online store in 3 days, final delivery in 2 weeks",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in multi_deadline))
        self.assertTrue(any("conflicting deadlines" in c.lower() for c in multi_deadline))

        tomorrow_risk = detect_request_conflicts(
            "Design a flyer, need it tomorrow",
            today=self.fixed_today,
        )
        self.assertTrue(any("deadline risk" in c.lower() for c in tomorrow_risk))

    @patch("ai.services.call_gemini_analysis")
    def test_analyze_endpoint_returns_conflicts_list(self, mock_gemini):
        mock_gemini.return_value = AnalysisResult(points=[], conflicts=[])
        resp = self.client.post(
            self.url,
            {"raw_text": "Full online store in 3 days", "project_type": "software"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json()
        self.assertIsInstance(data["conflicts"], list)
        self.assertTrue(any("deadline risk" in c.lower() for c in data["conflicts"]))
