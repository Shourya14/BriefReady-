from decimal import Decimal
import uuid
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from ai.services import GeminiConfigError, GeminiServiceError

from core.brief_versions import agree_brief, create_brief_version, update_draft_brief
from core.models import (
    AppUser,
    ApprovalStatus,
    Brief,
    Change,
    ChangeType,
    Project,
    ProjectTask,
    ProjectType,
    Source,
    TaskStatus,
)


class ChangesStage3Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_a = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya",
        )
        self.user_b = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="rahul@example.com",
            display_name="Rahul",
        )
        self.project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.v1 = create_brief_version(
            self.user_a,
            self.project,
            {
                "goal": "Logo for Meera's cake shop",
                "deliverables": ["Cake shop logo", "Social banner"],
                "features": ["Vector SVG", "Transparent PNG"],
            },
            mark_agreed=True,
        )
        self.client.force_authenticate(user=self.user_a)

    def test_brief_versioning_and_locking(self):
        # Agreed v1 is locked
        with self.assertRaises(ValidationError):
            update_draft_brief(self.v1, {"goal": "Tampered"})

        # Draft v2 can be edited, then agreed and locked
        v2 = create_brief_version(self.user_a, self.project, {"goal": "Draft 2"}, mark_agreed=False)
        self.assertEqual(v2.version, 2)
        self.assertFalse(v2.is_agreed)
        update_draft_brief(v2, {"goal": "Updated Draft 2"})
        agree_brief(v2)
        v2.refresh_from_db()
        self.assertTrue(v2.is_agreed)
        with self.assertRaises(ValidationError):
            update_draft_brief(v2, {"goal": "Should fail now"})

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        return_value=[
            {
                "change_type": "added",
                "summary": "Client requested a menu card.",
                "quote": "Can you also do a menu card?",
            }
        ],
    )
    def test_detect_changes_with_raw_text_uses_ai_and_sets_is_placeholder_false(self, _mock_ai):
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"raw_text": "Can you also do a menu card?"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertFalse(body["is_placeholder"])
        self.assertNotIn("placeholder_notice", body)
        self.assertEqual(len(body["changes"]), 1)
        chg = body["changes"][0]
        self.assertEqual(chg["change_type"], "added")
        self.assertEqual(chg["quote"], "Can you also do a menu card?")
        self.assertEqual(chg["summary"], "Client requested a menu card.")

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        return_value=[
            {
                "change_type": "removed",
                "summary": "Client dropped the Social banner.",
                "quote": "Please remove the Social banner from scope.",
            }
        ],
    )
    def test_detect_changes_using_source_id_verifies_quote_against_saved_source(self, _mock_ai):
        source = Source.objects.create(
            owner=self.user_a,
            project=self.project,
            raw_text="Please remove the Social banner from scope.",
        )
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"source_id": str(source.id)},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertFalse(res.json()["is_placeholder"])
        chg = res.json()["changes"][0]
        self.assertEqual(chg["source_id"], str(source.id))
        self.assertEqual(chg["change_type"], "removed")
        self.assertEqual(chg["quote"], "Please remove the Social banner from scope.")

    @patch("changes.views.compare_message_with_agreed_brief", return_value=[])
    def test_detect_changes_returns_200_empty_list_when_no_changes_found(self, _mock_ai):
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"raw_text": "Everything looks good, thanks!"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["changes"], [])
        self.assertFalse(body["is_placeholder"])
        self.assertIn("No changes found", body["detail"])

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        side_effect=GeminiConfigError("GEMINI_API_KEY is not configured."),
    )
    def test_gemini_config_error_returns_503_and_saves_nothing(self, _mock_ai):
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"raw_text": "Add a menu card"},
            format="json",
        )
        self.assertEqual(res.status_code, 503)
        self.assertEqual(Source.objects.filter(project=self.project).count(), 0)
        self.assertEqual(Change.objects.filter(project=self.project).count(), 0)

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        side_effect=GeminiServiceError("AI change comparison service is temporarily unavailable."),
    )
    def test_gemini_service_error_returns_502_and_saves_nothing(self, _mock_ai):
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"raw_text": "Add a menu card"},
            format="json",
        )
        self.assertEqual(res.status_code, 502)
        self.assertEqual(Source.objects.filter(project=self.project).count(), 0)
        self.assertEqual(Change.objects.filter(project=self.project).count(), 0)

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        return_value=[{"change_type": "added", "summary": "Fake", "quote": "not in message"}],
    )
    def test_unverified_quote_from_ai_returns_502_and_saves_nothing(self, _mock_ai):
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/",
            {"raw_text": "Add a menu card"},
            format="json",
        )
        self.assertEqual(res.status_code, 502)
        self.assertEqual(Source.objects.filter(project=self.project).count(), 0)
        self.assertEqual(Change.objects.filter(project=self.project).count(), 0)

    def test_detect_changes_requires_agreed_brief(self):
        other_project = Project.objects.create(
            owner=self.user_a, name="New Job", project_type=ProjectType.SOFTWARE
        )
        res = self.client.post(
            f"/api/v1/projects/{other_project.id}/changes/",
            {"raw_text": "Add dark mode"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_edit_time_and_charge_and_approve_builds_from_latest_agreed_brief(self):
        # Create two changes against v1
        c1 = Change.objects.create(
            owner=self.user_a,
            project=self.project,
            base_brief=self.v1,
            change_type=ChangeType.ADDED,
            summary="Menu card design",
            quote="Can you also do a menu card?",
        )
        c2 = Change.objects.create(
            owner=self.user_a,
            project=self.project,
            base_brief=self.v1,
            change_type=ChangeType.ADDED,
            summary="Sticker pack",
            quote="Also add stickers",
        )

        # Edit estimates on both
        p1 = self.client.patch(
            f"/api/v1/projects/{self.project.id}/changes/{c1.id}/",
            {"estimated_hours": "4.00", "estimated_charge": "4800.00"},
            format="json",
        )
        p2 = self.client.patch(
            f"/api/v1/projects/{self.project.id}/changes/{c2.id}/",
            {"estimated_hours": "2.50", "estimated_charge": "3000.00"},
            format="json",
        )
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p2.status_code, 200)

        # Approve first change -> creates v2
        a1 = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{c1.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(a1.status_code, 200)
        self.assertEqual(a1.json()["new_brief_version"], 2)

        # Approving the same change twice must NOT create another version
        a1_again = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{c1.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(a1_again.status_code, 400)
        self.assertEqual(Brief.objects.filter(project=self.project).count(), 2)

        # Approve second change (which was also made against v1) -> builds from latest agreed (v2) into v3
        a2 = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{c2.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(a2.status_code, 200)
        self.assertEqual(a2.json()["new_brief_version"], 3)

        v1_fresh = Brief.objects.get(project=self.project, version=1)
        v3 = Brief.objects.get(project=self.project, version=3)
        # v1 remains untouched
        self.assertEqual(v1_fresh.content["deliverables"], ["Cake shop logo", "Social banner"])
        # v3 contains both approved deliverables and cumulative extra hours & charge
        self.assertIn("Menu card design", v3.content["deliverables"])
        self.assertIn("Sticker pack", v3.content["deliverables"])
        self.assertEqual(len(v3.content["approved_changes"]), 2)
        self.assertEqual(Decimal(v3.content["extra_hours"]), Decimal("6.50"))
        self.assertEqual(Decimal(v3.content["extra_charge"]), Decimal("7800.00"))

    def test_conflict_cannot_be_approved_before_resolution(self):
        conflict = Change.objects.create(
            owner=self.user_a,
            project=self.project,
            base_brief=self.v1,
            change_type=ChangeType.CONFLICT,
            summary="Need full e-commerce store by tomorrow",
            quote="by tomorrow",
        )
        res = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{conflict.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        conflict.refresh_from_db()
        self.assertEqual(conflict.approval_status, ApprovalStatus.PENDING)

    def test_removed_change_does_not_leave_old_item_active(self):
        # Matching item is cleanly removed from deliverables
        rem = Change.objects.create(
            owner=self.user_a,
            project=self.project,
            base_brief=self.v1,
            change_type=ChangeType.REMOVED,
            summary="Remove Social banner",
            quote="Please drop the Social banner",
        )
        ok = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{rem.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        v2 = Brief.objects.get(project=self.project, version=2)
        self.assertNotIn("Social banner", v2.content["deliverables"])
        self.assertIn("Social banner", v2.content["removed_items"])

        # Ambiguous changed item without updated_content is rejected
        ambiguous = Change.objects.create(
            owner=self.user_a,
            project=self.project,
            base_brief=v2,
            change_type=ChangeType.CHANGED,
            summary="Use pastel palette",
            quote="Make it pastel",
        )
        blocked = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{ambiguous.id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)

        # Providing updated_content succeeds
        approved = self.client.post(
            f"/api/v1/projects/{self.project.id}/changes/{ambiguous.id}/approve/",
            {
                "updated_content": {
                    "goal": "Pastel logo for Meera's cake shop",
                    "deliverables": ["Cake shop logo (pastel)"],
                }
            },
            format="json",
        )
        self.assertEqual(approved.status_code, 200)
        v3 = Brief.objects.get(project=self.project, version=3)
        self.assertEqual(v3.content["deliverables"], ["Cake shop logo (pastel)"])

    def test_task_status_create_list_and_update(self):
        create_res = self.client.patch(
            f"/api/v1/projects/{self.project.id}/status/",
            {"title": "Logo concept", "status": TaskStatus.IN_PROGRESS},
            format="json",
        )
        self.assertEqual(create_res.status_code, 200)
        task_id = create_res.json()["task"]["id"]
        self.assertEqual(create_res.json()["task"]["status"], "in_progress")

        update_res = self.client.patch(
            f"/api/v1/projects/{self.project.id}/status/",
            {"task_id": task_id, "status": TaskStatus.DONE},
            format="json",
        )
        self.assertEqual(update_res.status_code, 200)
        self.assertEqual(update_res.json()["task"]["status"], "done")

        list_res = self.client.get(f"/api/v1/projects/{self.project.id}/status/")
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.json()["tasks"]), 1)

        # Agreed v1 was never touched by task status updates
        self.v1.refresh_from_db()
        self.assertNotIn("tasks", self.v1.content)

    def test_user_b_cannot_touch_project_changes_or_tasks(self):
        task = ProjectTask.objects.create(
            owner=self.user_a, project=self.project, title="Concept", status=TaskStatus.NOT_STARTED
        )
        self.client.force_authenticate(user=self.user_b)
        self.assertEqual(self.client.get(f"/api/v1/projects/{self.project.id}/changes/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/projects/{self.project.id}/status/").status_code, 404)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/projects/{self.project.id}/status/",
                {"task_id": str(task.id), "status": "done"},
                format="json",
            ).status_code,
            404,
        )
