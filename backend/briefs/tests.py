import uuid

from django.db import connection
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import (
    AppUser,
    EditedBy,
    Point,
    PointCategory,
    PointLabel,
    Project,
    ProjectType,
    Question,
    QuestionPriority,
    QuestionStatus,
)


class PointsAndQuestionsAPITests(APITestCase):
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
            completeness_score=0,
        )
        self.other_project = Project.objects.create(
            owner=self.other_user,
            name="Secret Project",
            project_type=ProjectType.SOFTWARE,
        )
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_requests_return_401(self):
        self.client.force_authenticate(user=None)
        res = self.client.get(reverse("project-points", kwargs={"project_id": self.project.id}))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        res = self.client.get(reverse("project-questions", kwargs={"project_id": self.project.id}))
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_and_patch_point_marks_user_edit_and_updates_completeness_score(self):
        pt = Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.UNCLEAR,
            text="Logo formats unclear",
            quote="logo",
            quote_verified=True,
            edited_by=EditedBy.AI,
            checklist_key="deliverable",
        )

        list_res = self.client.get(reverse("project-points", kwargs={"project_id": self.project.id}))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]["id"], str(pt.id))

        patch_res = self.client.patch(
            reverse("point-detail", kwargs={"project_id": self.project.id, "point_id": pt.id}),
            {"label": "confirmed", "text": "Logo delivered in SVG and PNG"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["label"], PointLabel.CONFIRMED)
        self.assertEqual(patch_res.data["text"], "Logo delivered in SVG and PNG")
        self.assertEqual(patch_res.data["edited_by"], EditedBy.USER)

        self.project.refresh_from_db()
        # 1 of 8 graphic_design checklist keys confirmed -> round(1/8 * 100) = 12
        self.assertEqual(self.project.completeness_score, 12)

    def test_cross_project_point_returns_404(self):
        other_pt = Point.objects.create(
            owner=self.other_user,
            project=self.other_project,
            category=PointCategory.BUDGET,
            label=PointLabel.MISSING,
            text="Budget missing",
        )
        res = self.client.patch(
            reverse("point-detail", kwargs={"project_id": self.project.id, "point_id": other_pt.id}),
            {"label": "confirmed"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class BriefsAPITests(APITestCase):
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
        self.client.force_authenticate(user=self.user)

    def test_create_brief_without_points_returns_400_and_skips_gemini(self):
        from unittest.mock import patch

        with patch("briefs.services.genai.Client") as mock_client:
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        mock_client.assert_not_called()

    def test_create_brief_enforces_to_be_confirmed_and_blocks_hallucinated_budget(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.CONFIRMED,
            text="Logo for Meera's cake shop",
            quote="logo for my cake shop",
            quote_verified=True,
            checklist_key="deliverable",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.UNCLEAR,
            text="Deadline is vague ('soon')",
            quote="soon",
            quote_verified=True,
            checklist_key="deadline",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.BUDGET,
            label=PointLabel.MISSING,
            text="Budget not mentioned",
            checklist_key="budget",
        )
        # Answered question resolves deadline even though the point was unclear.
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="When do you need this?",
            priority=QuestionPriority.PRICE_DEADLINE,
            category="deadline",
            answer="20 January 2027",
            status=QuestionStatus.ANSWERED,
        )

        hallucinated = BriefContent(
            goal="Create a modern logo for Meera's cake shop.",
            deliverables=["Cake shop logo"],
            deadline="20 January 2027",
            price="INR 99,999 (invented by model)",
            revisions="Unlimited",
            done_tests=["Logo delivered in agreed formats"],
            open_points=[],
            workflow_steps=["Concept", "Feedback", "Final delivery"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=hallucinated)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["version"], 1)
        self.assertFalse(res.data["is_agreed"])
        content = res.data["content"]
        self.assertEqual(content["deadline"], "20 January 2027")
        self.assertEqual(content["price"], "To be confirmed")
        self.assertEqual(content["revisions"], "To be confirmed")
        self.assertIn("budget", content["open_points"])
        self.assertTrue(any("(proposal)" in t for t in content["done_tests"]))

    def test_versioning_agreeing_and_locking(self):
        from core.models import Brief

        b1 = Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            content={"goal": "v1 goal"},
        )
        b2 = Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=2,
            content={"goal": "v2 goal"},
        )

        list_res = self.client.get(reverse("project-briefs", kwargs={"project_id": self.project.id}))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([b["version"] for b in list_res.data], [2, 1])

        # Edit draft v2
        patch_res = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": b2.id}),
            {"content": {"goal": "v2 updated goal"}},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["content"]["goal"], "v2 updated goal")

        # Agree v2
        agree_res = self.client.post(
            reverse("brief-agree", kwargs={"project_id": self.project.id, "brief_id": b2.id})
        )
        self.assertEqual(agree_res.status_code, status.HTTP_200_OK)
        self.assertTrue(agree_res.data["is_agreed"])
        self.assertIsNotNone(agree_res.data["agreed_at"])

        # Editing agreed v2 fails with 400
        locked_res = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": b2.id}),
            {"content": {"goal": "should fail"}},
            format="json",
        )
        self.assertEqual(locked_res.status_code, status.HTTP_400_BAD_REQUEST)
        b1.refresh_from_db()
        self.assertEqual(b1.content["goal"], "v1 goal")

    def test_other_users_project_and_cross_project_brief_return_404(self):
        from core.models import Brief

        other_brief = Brief.objects.create(
            owner=self.other_user,
            project=self.other_project,
            version=1,
            content={"goal": "secret"},
        )
        res_list = self.client.get(reverse("project-briefs", kwargs={"project_id": self.other_project.id}))
        self.assertEqual(res_list.status_code, status.HTTP_404_NOT_FOUND)

        res_cross = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": other_brief.id}),
            {"content": {"goal": "hijack"}},
            format="json",
        )
        self.assertEqual(res_cross.status_code, status.HTTP_404_NOT_FOUND)

    def test_invented_deliverable_and_file_format_are_not_saved_as_fact(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        # Only a context point is confirmed; deliverable and formats are missing/unclear.
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.CONTEXT,
            label=PointLabel.CONFIRMED,
            text="Bakery rebrand project",
            quote="bakery",
            quote_verified=True,
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.MISSING,
            text="Deliverable not confirmed",
            checklist_key="deliverable",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.OTHER,
            label=PointLabel.MISSING,
            text="File formats not specified",
            checklist_key="formats",
        )

        hallucinated = BriefContent(
            goal="Bakery rebrand project",
            deliverables=["Full brand kit and SVG/EPS logo files"],
            features=["Print-ready CMYK templates"],
            out_of_scope=["Social media posts"],
            materials=["Brand guidelines PDF"],
            deadline="To be confirmed",
            price="To be confirmed",
            revisions="To be confirmed",
            done_tests=["Files delivered"],
            open_points=[],
            workflow_steps=["Kickoff"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=hallucinated)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["deliverables"], [])
        self.assertEqual(content["features"], [])
        self.assertEqual(content["out_of_scope"], ["To be confirmed"])
        self.assertEqual(content["materials"], ["To be confirmed"])
        self.assertIn("deliverable", content["open_points"])
        self.assertIn("formats", content["open_points"])
        self.assertTrue(any("(proposal)" in t for t in content["done_tests"]))

    def test_confirmed_deadline_and_budget_override_mocked_gemini_values(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.CONFIRMED,
            text="15 January",
            quote="15 January",
            quote_verified=True,
            checklist_key="deadline",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.BUDGET,
            label=PointLabel.CONFIRMED,
            text="Rs 2000",
            quote="Rs 2000",
            quote_verified=True,
            checklist_key="budget",
        )

        gemini_different = BriefContent(
            goal="Cake shop logo",
            deliverables=[],
            deadline="30 March",
            price="Rs 50000",
            revisions="To be confirmed",
            done_tests=["Logo approved"],
            open_points=[],
            workflow_steps=["Design", "Deliver"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=gemini_different)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["deadline"], "15 January")
        self.assertEqual(content["price"], "Rs 2000")

    def test_invented_facts_in_goal_workflow_steps_and_done_tests(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.CONFIRMED,
            text="Logo for cake shop",
            quote="logo for my cake shop",
            quote_verified=True,
            checklist_key="deliverable",
        )

        gemini_invented = BriefContent(
            goal="Build an e-commerce website and deliver 10 posters by 5 May for Rs 50000",
            deliverables=["E-commerce site"],
            done_tests=["Site deployed to AWS with 10 posters"],
            workflow_steps=["Deliver 10 posters by 5 May", "Collect Rs 50000"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=gemini_invented)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["goal"], "Logo for cake shop")
        self.assertNotIn("e-commerce", content["goal"].lower())
        self.assertTrue(all("(proposal)" in s for s in content["workflow_steps"]))
        self.assertFalse(any("5 May" in s or "50000" in s for s in content["workflow_steps"]))
        self.assertTrue(all("(proposal)" in t for t in content["done_tests"]))

    def test_questions_ranked_and_crud(self):
        q_style = Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What colours do you prefer?",
            priority=QuestionPriority.STYLE,
            category="colours",
        )
        q_price = Question.objects.create(
            owner=self.user,
            project=self.project,
            text="What is your budget?",
            priority=QuestionPriority.PRICE_DEADLINE,
            category="budget",
        )
        q_scope = Question.objects.create(
            owner=self.user,
            project=self.project,
            text="Which file formats do you need?",
            priority=QuestionPriority.SCOPE,
            category="formats",
        )

        list_res = self.client.get(reverse("project-questions", kwargs={"project_id": self.project.id}))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["id"] for item in list_res.data],
            [str(q_price.id), str(q_scope.id), str(q_style.id)],
        )

        create_res = self.client.post(
            reverse("project-questions", kwargs={"project_id": self.project.id}),
            {
                "text": "How many revision rounds do you need?",
                "priority": "scope",
                "category": "revisions",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["status"], QuestionStatus.OPEN)

        patch_res = self.client.patch(
            reverse(
                "question-detail",
                kwargs={"project_id": self.project.id, "question_id": create_res.data["id"]},
            ),
            {"answer": "2 revision rounds.", "status": "answered"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["answer"], "2 revision rounds.")
        self.assertEqual(patch_res.data["status"], QuestionStatus.ANSWERED)

    def test_cross_project_question_returns_404(self):
        other_q = Question.objects.create(
            owner=self.other_user,
            project=self.other_project,
            text="Other project question",
            priority=QuestionPriority.SCOPE,
        )
        res = self.client.patch(
            reverse("question-detail", kwargs={"project_id": self.project.id, "question_id": other_q.id}),
            {"status": "answered"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)


class BriefsAPITests(APITestCase):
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
        self.client.force_authenticate(user=self.user)

    def test_create_brief_without_points_returns_400_and_skips_gemini(self):
        from unittest.mock import patch

        with patch("briefs.services.genai.Client") as mock_client:
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        mock_client.assert_not_called()

    def test_create_brief_enforces_to_be_confirmed_and_blocks_hallucinated_budget(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.CONFIRMED,
            text="Logo for Meera's cake shop",
            quote="logo for my cake shop",
            quote_verified=True,
            checklist_key="deliverable",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.UNCLEAR,
            text="Deadline is vague ('soon')",
            quote="soon",
            quote_verified=True,
            checklist_key="deadline",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.BUDGET,
            label=PointLabel.MISSING,
            text="Budget not mentioned",
            checklist_key="budget",
        )
        # Answered question resolves deadline even though the point was unclear.
        Question.objects.create(
            owner=self.user,
            project=self.project,
            text="When do you need this?",
            priority=QuestionPriority.PRICE_DEADLINE,
            category="deadline",
            answer="20 January 2027",
            status=QuestionStatus.ANSWERED,
        )

        hallucinated = BriefContent(
            goal="Create a modern logo for Meera's cake shop.",
            deliverables=["Cake shop logo"],
            deadline="20 January 2027",
            price="INR 99,999 (invented by model)",
            revisions="Unlimited",
            done_tests=["Logo delivered in agreed formats"],
            open_points=[],
            workflow_steps=["Concept", "Feedback", "Final delivery"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=hallucinated)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["version"], 1)
        self.assertFalse(res.data["is_agreed"])
        content = res.data["content"]
        self.assertEqual(content["deadline"], "20 January 2027")
        self.assertEqual(content["price"], "To be confirmed")
        self.assertEqual(content["revisions"], "To be confirmed")
        self.assertIn("budget", content["open_points"])
        self.assertTrue(any("(proposal)" in t for t in content["done_tests"]))

    def test_versioning_agreeing_and_locking(self):
        from core.models import Brief

        b1 = Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=1,
            content={"goal": "v1 goal"},
        )
        b2 = Brief.objects.create(
            owner=self.user,
            project=self.project,
            version=2,
            content={"goal": "v2 goal"},
        )

        list_res = self.client.get(reverse("project-briefs", kwargs={"project_id": self.project.id}))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual([b["version"] for b in list_res.data], [2, 1])

        # Edit draft v2
        patch_res = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": b2.id}),
            {"content": {"goal": "v2 updated goal"}},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["content"]["goal"], "v2 updated goal")

        # Agree v2
        agree_res = self.client.post(
            reverse("brief-agree", kwargs={"project_id": self.project.id, "brief_id": b2.id})
        )
        self.assertEqual(agree_res.status_code, status.HTTP_200_OK)
        self.assertTrue(agree_res.data["is_agreed"])
        self.assertIsNotNone(agree_res.data["agreed_at"])

        # Editing agreed v2 fails with 400
        locked_res = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": b2.id}),
            {"content": {"goal": "should fail"}},
            format="json",
        )
        self.assertEqual(locked_res.status_code, status.HTTP_400_BAD_REQUEST)
        b1.refresh_from_db()
        self.assertEqual(b1.content["goal"], "v1 goal")

    def test_other_users_project_and_cross_project_brief_return_404(self):
        from core.models import Brief

        other_brief = Brief.objects.create(
            owner=self.other_user,
            project=self.other_project,
            version=1,
            content={"goal": "secret"},
        )
        res_list = self.client.get(reverse("project-briefs", kwargs={"project_id": self.other_project.id}))
        self.assertEqual(res_list.status_code, status.HTTP_404_NOT_FOUND)

        res_cross = self.client.patch(
            reverse("brief-detail", kwargs={"project_id": self.project.id, "brief_id": other_brief.id}),
            {"content": {"goal": "hijack"}},
            format="json",
        )
        self.assertEqual(res_cross.status_code, status.HTTP_404_NOT_FOUND)

    def test_invented_deliverable_and_file_format_are_not_saved_as_fact(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        # Only a context point is confirmed; deliverable and formats are missing/unclear.
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.CONTEXT,
            label=PointLabel.CONFIRMED,
            text="Bakery rebrand project",
            quote="bakery",
            quote_verified=True,
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.MISSING,
            text="Deliverable not confirmed",
            checklist_key="deliverable",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.OTHER,
            label=PointLabel.MISSING,
            text="File formats not specified",
            checklist_key="formats",
        )

        hallucinated = BriefContent(
            goal="Bakery rebrand project",
            deliverables=["Full brand kit and SVG/EPS logo files"],
            features=["Print-ready CMYK templates"],
            out_of_scope=["Social media posts"],
            materials=["Brand guidelines PDF"],
            deadline="To be confirmed",
            price="To be confirmed",
            revisions="To be confirmed",
            done_tests=["Files delivered"],
            open_points=[],
            workflow_steps=["Kickoff"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=hallucinated)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["deliverables"], [])
        self.assertEqual(content["features"], [])
        self.assertEqual(content["out_of_scope"], ["To be confirmed"])
        self.assertEqual(content["materials"], ["To be confirmed"])
        self.assertIn("deliverable", content["open_points"])
        self.assertIn("formats", content["open_points"])
        self.assertTrue(any("(proposal)" in t for t in content["done_tests"]))

    def test_confirmed_deadline_and_budget_override_mocked_gemini_values(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DEADLINE,
            label=PointLabel.CONFIRMED,
            text="15 January",
            quote="15 January",
            quote_verified=True,
            checklist_key="deadline",
        )
        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.BUDGET,
            label=PointLabel.CONFIRMED,
            text="Rs 2000",
            quote="Rs 2000",
            quote_verified=True,
            checklist_key="budget",
        )

        gemini_different = BriefContent(
            goal="Cake shop logo",
            deliverables=[],
            deadline="30 March",
            price="Rs 50000",
            revisions="To be confirmed",
            done_tests=["Logo approved"],
            open_points=[],
            workflow_steps=["Design", "Deliver"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=gemini_different)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["deadline"], "15 January")
        self.assertEqual(content["price"], "Rs 2000")

    def test_invented_facts_in_goal_workflow_steps_and_done_tests(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch
        from django.test import override_settings
        from briefs.schemas import BriefContent

        Point.objects.create(
            owner=self.user,
            project=self.project,
            category=PointCategory.DELIVERABLE,
            label=PointLabel.CONFIRMED,
            text="Logo for cake shop",
            quote="logo for my cake shop",
            quote_verified=True,
            checklist_key="deliverable",
        )

        gemini_invented = BriefContent(
            goal="Build an e-commerce website and deliver 10 posters by 5 May for Rs 50000",
            deliverables=["E-commerce site"],
            done_tests=["Site deployed to AWS with 10 posters"],
            workflow_steps=["Deliver 10 posters by 5 May", "Collect Rs 50000"],
        )

        mock_instance = MagicMock()
        mock_instance.models.generate_content.return_value = SimpleNamespace(parsed=gemini_invented)

        with override_settings(GEMINI_API_KEY="test-key"), patch(
            "briefs.services.genai.Client", return_value=mock_instance
        ):
            res = self.client.post(reverse("project-briefs", kwargs={"project_id": self.project.id}))

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        content = res.data["content"]
        self.assertEqual(content["goal"], "Logo for cake shop")
        self.assertNotIn("e-commerce", content["goal"].lower())
        self.assertTrue(all("(proposal)" in s for s in content["workflow_steps"]))
        self.assertFalse(any("5 May" in s or "50000" in s for s in content["workflow_steps"]))
        self.assertTrue(all("(proposal)" in t for t in content["done_tests"]))
