import uuid

from django.test import TestCase
from rest_framework.test import APIClient

from core.models import AppUser, Chat, Message, Project, ProjectType, Source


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
