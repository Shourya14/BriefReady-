from pathlib import Path
import tempfile
import uuid
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from core.models import (
    AppUser,
    Brief,
    Change,
    Chat,
    Message,
    Point,
    Profile,
    Project,
    ProjectTask,
    ProjectType,
    Question,
    Source,
)


class ProjectsStage1Tests(TestCase):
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
        self.client.force_authenticate(user=self.user_a)

    def test_create_list_get_and_update_project(self):
        create_res = self.client.post(
            "/api/v1/projects/",
            {
                "name": "Cake Shop Logo",
                "client_name": "Meera's Bakery",
                "project_type": ProjectType.GRAPHIC_DESIGN,
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, 201)
        project_id = create_res.json()["id"]
        self.assertEqual(create_res.json()["name"], "Cake Shop Logo")

        list_res = self.client.get("/api/v1/projects/")
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.json()), 1)

        detail_res = self.client.get(f"/api/v1/projects/{project_id}/")
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.json()["client_name"], "Meera's Bakery")

        patch_res = self.client.patch(
            f"/api/v1/projects/{project_id}/",
            {"status": "active", "name": "Cake Shop Brand Logo"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.json()["status"], "active")
        self.assertEqual(patch_res.json()["name"], "Cake Shop Brand Logo")

    def test_project_rejects_invalid_type_or_blank_name(self):
        bad_type = self.client.post(
            "/api/v1/projects/",
            {"name": "Test", "project_type": "invalid_type"},
            format="json",
        )
        self.assertEqual(bad_type.status_code, 400)

        blank_name = self.client.post(
            "/api/v1/projects/",
            {"name": "   ", "project_type": "software"},
            format="json",
        )
        self.assertEqual(blank_name.status_code, 400)

    def test_unassigned_and_project_chats_stay_separate(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )

        home_res = self.client.post("/api/v1/chats/", {"title": "Home note"}, format="json")
        self.assertEqual(home_res.status_code, 201)
        self.assertIsNone(home_res.json()["project_id"])

        proj_chat_res = self.client.post(
            f"/api/v1/projects/{project.id}/chats/",
            {"title": "Initial client request"},
            format="json",
        )
        self.assertEqual(proj_chat_res.status_code, 201)
        self.assertEqual(proj_chat_res.json()["project_id"], str(project.id))

        unassigned_list = self.client.get("/api/v1/chats/").json()
        project_list = self.client.get(f"/api/v1/projects/{project.id}/chats/").json()

        self.assertEqual(len(unassigned_list), 1)
        self.assertEqual(unassigned_list[0]["title"], "Home note")
        self.assertEqual(len(project_list), 1)
        self.assertEqual(project_list[0]["title"], "Initial client request")

    def test_messages_saved_in_order_and_inherit_chat_project(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        chat = Chat.objects.create(owner=self.user_a, project=project, title="Request")

        r1 = self.client.post(
            f"/api/v1/chats/{chat.id}/messages/",
            {"content": "Design a simple, modern logo for my cake shop soon."},
            format="json",
        )
        r2 = self.client.post(
            f"/api/v1/chats/{chat.id}/messages/",
            {"content": "Need it by 20 January.", "action_type": "analyse_request"},
            format="json",
        )
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r1.json()["project_id"], str(project.id))

        listed = self.client.get(f"/api/v1/chats/{chat.id}/messages/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 2)
        self.assertEqual(listed.json()[0]["content"], "Design a simple, modern logo for my cake shop soon.")

        # Messages cannot be edited/deleted via this endpoint
        self.assertEqual(self.client.patch(f"/api/v1/chats/{chat.id}/messages/").status_code, 405)

    def test_sources_are_saved_with_source_type_and_date_and_are_immutable(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        res = self.client.post(
            f"/api/v1/projects/{project.id}/sources/",
            {
                "source_type": "paste",
                "title": "First WhatsApp message",
                "raw_text": "Design a simple, modern logo for my cake shop soon.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertEqual(body["source_type"], "paste")
        self.assertEqual(body["raw_text"], "Design a simple, modern logo for my cake shop soon.")
        self.assertTrue(body["received_at"])

        listed = self.client.get(f"/api/v1/projects/{project.id}/sources/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)

        # Original client messages must remain unchanged (no PATCH/PUT/DELETE)
        self.assertEqual(self.client.patch(f"/api/v1/projects/{project.id}/sources/").status_code, 405)
        self.assertEqual(self.client.put(f"/api/v1/projects/{project.id}/sources/").status_code, 405)
        self.assertEqual(self.client.delete(f"/api/v1/projects/{project.id}/sources/").status_code, 405)
        self.assertEqual(Source.objects.filter(project=project).count(), 1)

    def test_assign_project_requires_explicit_confirmation(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        chat = Chat.objects.create(owner=self.user_a, project=None, title="New chat")
        msg = Message.objects.create(
            owner=self.user_a,
            chat=chat,
            project=None,
            role="user",
            content="Can you make a pink logo for my cake shop?",
        )

        # Missing confirm -> rejected
        no_confirm = self.client.post(
            f"/api/v1/chats/{chat.id}/assign-project/",
            {"project_id": str(project.id)},
            format="json",
        )
        self.assertEqual(no_confirm.status_code, 400)
        chat.refresh_from_db()
        self.assertIsNone(chat.project_id)

        # Explicit confirm=true -> succeeds and syncs message.project
        ok = self.client.post(
            f"/api/v1/chats/{chat.id}/assign-project/",
            {"project_id": str(project.id), "confirm": True},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["project_id"], str(project.id))
        msg.refresh_from_db()
        self.assertEqual(msg.project_id, project.id)

        # Refuses to silently move chat to a different project
        other_project = Project.objects.create(
            owner=self.user_a,
            name="Website Redesign",
            project_type=ProjectType.SOFTWARE,
        )
        reassign = self.client.post(
            f"/api/v1/chats/{chat.id}/assign-project/",
            {"project_id": str(other_project.id), "confirm": True},
            format="json",
        )
        self.assertEqual(reassign.status_code, 400)
        chat.refresh_from_db()
        self.assertEqual(chat.project_id, project.id)

    def test_other_user_cannot_assign_or_read_projects_and_chats(self):
        project_b = Project.objects.create(
            owner=self.user_b,
            name="Rahul Secret Job",
            project_type=ProjectType.SOFTWARE,
        )
        chat_a = Chat.objects.create(owner=self.user_a, project=None, title="Priya chat")

        self.assertEqual(self.client.get(f"/api/v1/projects/{project_b.id}/").status_code, 404)
        self.assertEqual(
            self.client.post(
                f"/api/v1/chats/{chat_a.id}/assign-project/",
                {"project_id": str(project_b.id), "confirm": True},
                format="json",
            ).status_code,
            404,
        )

    def test_delete_project_requires_confirmation_and_owner(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )

        # Missing confirm -> 400, project stays intact
        no_confirm = self.client.delete(
            f"/api/v1/projects/{project.id}/",
            {},
            format="json",
        )
        self.assertEqual(no_confirm.status_code, 400)
        self.assertTrue(Project.objects.filter(id=project.id).exists())

        # Another user -> 404, project stays intact
        self.client.force_authenticate(user=self.user_b)
        other_user = self.client.delete(
            f"/api/v1/projects/{project.id}/",
            {"confirm": True},
            format="json",
        )
        self.assertEqual(other_user.status_code, 404)
        self.assertTrue(Project.objects.filter(id=project.id).exists())

    def test_delete_project_cascades_all_project_data_and_files_but_keeps_profile_and_other_projects(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                profile = Profile.objects.create(
                    user=self.user_a,
                    skills=["Logo design"],
                )
                target = Project.objects.create(
                    owner=self.user_a,
                    name="Cake Shop Logo",
                    project_type=ProjectType.GRAPHIC_DESIGN,
                )
                other_project = Project.objects.create(
                    owner=self.user_a,
                    name="Portfolio Site",
                    project_type=ProjectType.SOFTWARE,
                )
                other_source = Source.objects.create(
                    owner=self.user_a,
                    project=other_project,
                    raw_text="Keep this project intact",
                )

                # Populate every project-owned table on target
                chat = Chat.objects.create(owner=self.user_a, project=target, title="Main")
                Message.objects.create(
                    owner=self.user_a, chat=chat, project=target, role="user", content="Hello"
                )
                uploaded_file = Path(tmpdir) / "brief.pdf"
                uploaded_file.write_bytes(b"%PDF-1.4\ntest")
                src = Source.objects.create(
                    owner=self.user_a,
                    project=target,
                    raw_text="Design a cake shop logo",
                    file_name="brief.pdf",
                    file_path="brief.pdf",
                )
                pt = Point.objects.create(
                    owner=self.user_a, project=target, source=src, text="Logo"
                )
                Question.objects.create(
                    owner=self.user_a, project=target, point=pt, text="Budget?"
                )
                agreed_brief = Brief.objects.create(
                    owner=self.user_a,
                    project=target,
                    version=1,
                    is_agreed=True,
                    content={"goal": "Cake shop logo"},
                )
                Change.objects.create(
                    owner=self.user_a,
                    project=target,
                    base_brief=agreed_brief,
                    source=src,
                    summary="Add menu card",
                )
                ProjectTask.objects.create(
                    owner=self.user_a,
                    project=target,
                    brief=agreed_brief,
                    title="Logo concept",
                )

                with self.captureOnCommitCallbacks(execute=True):
                    res = self.client.delete(
                        f"/api/v1/projects/{target.id}/",
                        {"confirm": True},
                        format="json",
                    )
                self.assertEqual(res.status_code, 204)

                # Target project and all child records + disk file are deleted
                self.assertFalse(Project.objects.filter(id=target.id).exists())
                self.assertEqual(Chat.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Message.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Source.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Point.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Question.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Brief.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(Change.objects.filter(project_id=target.id).count(), 0)
                self.assertEqual(ProjectTask.objects.filter(project_id=target.id).count(), 0)
                self.assertFalse(uploaded_file.exists())

                # User profile and other projects remain untouched
                self.assertTrue(Profile.objects.filter(id=profile.id).exists())
                self.assertTrue(Project.objects.filter(id=other_project.id).exists())
                self.assertTrue(Source.objects.filter(id=other_source.id).exists())

    def test_delete_project_logs_and_succeeds_if_file_cleanup_fails_after_commit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with override_settings(MEDIA_ROOT=tmpdir):
                target = Project.objects.create(
                    owner=self.user_a,
                    name="Cake Shop Logo",
                    project_type=ProjectType.GRAPHIC_DESIGN,
                )
                uploaded_file = Path(tmpdir) / "locked.pdf"
                uploaded_file.write_bytes(b"%PDF-1.4\ntest")
                Source.objects.create(
                    owner=self.user_a,
                    project=target,
                    raw_text="Design a logo",
                    file_name="locked.pdf",
                    file_path="locked.pdf",
                )

                with self.assertLogs("projects.views", level="WARNING") as logs:
                    with patch.object(Path, "unlink", side_effect=OSError("Disk error")):
                        with self.captureOnCommitCallbacks(execute=True):
                            res = self.client.delete(
                                f"/api/v1/projects/{target.id}/",
                                {"confirm": True},
                                format="json",
                            )

                self.assertEqual(res.status_code, 204)
                self.assertFalse(Project.objects.filter(id=target.id).exists())
                self.assertTrue(any("locked.pdf" in msg for msg in logs.output))

    def test_suggest_project_clear_match_does_not_move_chat(self):
        project = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        chat = Chat.objects.create(owner=self.user_a, project=None, title="New chat")

        res = self.client.post(
            f"/api/v1/chats/{chat.id}/suggest-project/",
            {"message": "Can we make the cake shop logo pink?"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["suggested_project_id"], str(project.id))
        self.assertEqual(body["suggested_project_name"], "Cake Shop Logo")
        self.assertTrue(body["requires_confirmation"])
        self.assertGreater(body["confidence"], 0.45)

        # Chat must NOT be moved without explicit confirmation
        chat.refresh_from_db()
        self.assertIsNone(chat.project_id)

    def test_suggest_project_no_match_returns_none(self):
        Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        chat = Chat.objects.create(owner=self.user_a, project=None, title="New chat")

        res = self.client.post(
            f"/api/v1/chats/{chat.id}/suggest-project/",
            {"message": "Build an embedded temperature sensor firmware in C"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIsNone(body["suggested_project_id"])
        self.assertTrue(body["requires_confirmation"])

    def test_suggest_project_two_similar_projects_returns_none(self):
        Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        chat = Chat.objects.create(owner=self.user_a, project=None, title="New chat")

        res = self.client.post(
            f"/api/v1/chats/{chat.id}/suggest-project/",
            {"message": "Update the cake shop logo for Meera's Bakery"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.json()["suggested_project_id"])

    def test_suggest_project_rejects_another_users_chat(self):
        chat_b = Chat.objects.create(owner=self.user_b, project=None, title="Rahul chat")
        res = self.client.post(
            f"/api/v1/chats/{chat_b.id}/suggest-project/",
            {"message": "Cake shop logo"},
            format="json",
        )
        self.assertEqual(res.status_code, 404)
        
    def test_list_endpoints_only_return_current_users_data(self):
        project_a = Project.objects.create(
            owner=self.user_a,
            name="Priya Project",
            project_type=ProjectType.SOFTWARE,
        )
        project_b = Project.objects.create(
            owner=self.user_b,
            name="Rahul Project",
            project_type=ProjectType.SOFTWARE,
        )

        chat_a = Chat.objects.create(
            owner=self.user_a,
            project=None,
            title="Priya Chat",
        )
        chat_b = Chat.objects.create(
            owner=self.user_b,
            project=None,
            title="Rahul Chat",
        )

        # Project list must contain only User A's project.
        projects_res = self.client.get("/api/v1/projects/")
        self.assertEqual(projects_res.status_code, 200)
        project_ids = {item["id"] for item in projects_res.json()}
        self.assertEqual(project_ids, {str(project_a.id)})

        # Unassigned chat list must contain only User A's chat.
        chats_res = self.client.get("/api/v1/chats/")
        self.assertEqual(chats_res.status_code, 200)
        chat_ids = {item["id"] for item in chats_res.json()}
        self.assertEqual(chat_ids, {str(chat_a.id)})

        # Project chat list must not expose another user's data.
        project_chats_res = self.client.get(
            f"/api/v1/projects/{project_a.id}/chats/"
        )
        self.assertEqual(project_chats_res.status_code, 200)
        self.assertEqual(project_chats_res.json(), [])
