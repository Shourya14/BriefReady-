import datetime
import uuid
from unittest.mock import patch

import jwt
from django.core.exceptions import ValidationError
from django.http import Http404
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .brief_versions import create_brief_version
from .models import (
    AppUser,
    Brief,
    Change,
    Chat,
    Message,
    MessageRole,
    Point,
    Profile,
    Project,
    ProjectTask,
    ProjectType,
    Question,
    QuestionPriority,
    Source,
)
from .permissions import (
    get_owned_brief_or_404,
    get_owned_change_or_404,
    get_owned_chat_or_404,
    get_owned_point_or_404,
    get_owned_project_or_404,
    get_owned_question_or_404,
    get_owned_source_or_404,
)

TEST_SUPABASE_URL = "https://demo-project.supabase.co"
TEST_JWT_SECRET = "test-hs256-secret-key-for-unit-tests-only-32bytes"


def _make_token(
    sub=None,
    email="priya@example.com",
    aud="authenticated",
    iss=f"{TEST_SUPABASE_URL}/auth/v1",
    exp_offset_seconds=3600,
    include_aud=True,
    include_iss=True,
    secret=TEST_JWT_SECRET,
) -> str:
    payload = {
        "sub": str(sub or uuid.uuid4()),
        "email": email,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(seconds=exp_offset_seconds),
        "user_metadata": {"full_name": "Priya Nair"},
    }
    if include_aud:
        payload["aud"] = aud
    if include_iss:
        payload["iss"] = iss
    return jwt.encode(payload, secret, algorithm="HS256")


class CoreSkeletonTests(TestCase):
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
        self.project_a = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera's Bakery",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.project_b = Project.objects.create(
            owner=self.user_a,
            name="Portfolio Website",
            client_name="Arjun",
            project_type=ProjectType.SOFTWARE,
        )
        self.chat_a = Chat.objects.create(
            owner=self.user_a,
            project=self.project_a,
            title="Initial chat",
        )

    def test_health_endpoint_is_public(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertIn("gemini_model", response.json())

    def test_protected_endpoints_reject_unauthenticated_users(self):
        for url in (
            "/api/v1/auth/me/",
            "/api/v1/profiles/me/",
            "/api/v1/projects/",
            "/api/v1/chats/",
            f"/api/v1/chats/{self.chat_a.id}/messages/",
            f"/api/v1/projects/{self.project_a.id}/",
            f"/api/v1/projects/{self.project_a.id}/analyze/",
            f"/api/v1/projects/{self.project_a.id}/briefs/",
            f"/api/v1/projects/{self.project_a.id}/changes/",
            f"/api/v1/projects/{self.project_a.id}/files/pdf/",
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 401, f"Failed for {url}")

    def test_user_cannot_access_another_users_project(self):
        owned = get_owned_project_or_404(self.user_a, self.project_a.id)
        self.assertEqual(owned.id, self.project_a.id)

        with self.assertRaises(Http404):
            get_owned_project_or_404(self.user_b, self.project_a.id)

    def test_user_cannot_access_another_users_chat(self):
        owned = get_owned_chat_or_404(self.user_a, self.chat_a.id)
        self.assertEqual(owned.id, self.chat_a.id)

        with self.assertRaises(Http404):
            get_owned_chat_or_404(self.user_b, self.chat_a.id)

        self.client.force_authenticate(user=self.user_b)
        self.assertEqual(self.client.get(f"/api/v1/chats/{self.chat_a.id}/messages/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/v1/chats/{self.chat_a.id}/messages/").status_code, 404)
        self.assertEqual(
            self.client.post(f"/api/v1/chats/{self.chat_a.id}/suggest-project/").status_code, 404
        )
        self.assertEqual(
            self.client.post(f"/api/v1/chats/{self.chat_a.id}/assign-project/").status_code, 404
        )

    def test_owner_hits_live_chats_and_suggest(self):
        self.client.force_authenticate(user=self.user_a)
        self.assertEqual(self.client.get("/api/v1/chats/").status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/chats/{self.chat_a.id}/messages/").status_code, 200)
        self.assertEqual(
            self.client.post(
                f"/api/v1/chats/{self.chat_a.id}/suggest-project/",
                {"message": "Cake shop logo"},
                format="json",
            ).status_code,
            200,
        )

    def test_cross_project_source_link_is_rejected(self):
        source_a = Source.objects.create(
            owner=self.user_a,
            project=self.project_a,
            raw_text="Logo for my cake shop",
        )
        point_wrong_project = Point(
            owner=self.user_a,
            project=self.project_b,
            source=source_a,
            text="Mismatched source",
        )
        with self.assertRaises(ValidationError):
            point_wrong_project.clean()

    def test_cross_project_message_is_rejected(self):
        msg_wrong_project = Message(
            owner=self.user_a,
            chat=self.chat_a,
            project=self.project_b,
            role=MessageRole.USER,
            content="Should not mix projects",
        )
        with self.assertRaises(ValidationError):
            msg_wrong_project.clean()


@override_settings(
    SUPABASE_URL=TEST_SUPABASE_URL,
    SUPABASE_JWKS_URL="",
    SUPABASE_JWT_SECRET=TEST_JWT_SECRET,
)
class SupabaseJWTVerificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_valid_token_with_matching_aud_and_iss_succeeds(self):
        sub = uuid.uuid4()
        token = _make_token(sub=sub, email="verified@example.com")
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["supabase_user_id"], str(sub))
        self.assertEqual(body["email"], "verified@example.com")

    def test_wrong_audience_is_rejected(self):
        token = _make_token(aud="wrong-audience")
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)

    def test_wrong_issuer_is_rejected(self):
        token = _make_token(iss="https://evil.example.com/auth/v1")
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)

    def test_missing_audience_is_rejected(self):
        token = _make_token(include_aud=False)
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)

    def test_missing_issuer_is_rejected(self):
        token = _make_token(include_iss=False)
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)

    def test_expired_token_is_rejected(self):
        token = _make_token(exp_offset_seconds=-60)
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)

    @override_settings(SUPABASE_URL="")
    def test_missing_supabase_url_setting_fails_closed(self):
        token = _make_token()
        response = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(response.status_code, 401)


class Stage2OwnershipAndIsolationTests(TestCase):
    """Stage 2: Strict owner verification and cross-project isolation."""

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
        self.project_a1 = Project.objects.create(
            owner=self.user_a,
            name="Cake Shop Logo",
            client_name="Meera",
            project_type=ProjectType.GRAPHIC_DESIGN,
        )
        self.project_a2 = Project.objects.create(
            owner=self.user_a,
            name="Portfolio Site",
            client_name="Arjun",
            project_type=ProjectType.SOFTWARE,
        )
        self.project_b1 = Project.objects.create(
            owner=self.user_b,
            name="Rahul App",
            client_name="Client B",
            project_type=ProjectType.SOFTWARE,
        )
        self.chat_a_proj = Chat.objects.create(
            owner=self.user_a, project=self.project_a1, title="Project A1 chat"
        )
        self.chat_a_unassigned = Chat.objects.create(
            owner=self.user_a, project=None, title="Unassigned A chat"
        )
        self.chat_b_unassigned = Chat.objects.create(
            owner=self.user_b, project=None, title="Unassigned B chat"
        )
        self.source_a1 = Source.objects.create(
            owner=self.user_a, project=self.project_a1, raw_text="Cake shop logo"
        )
        self.point_a1 = Point.objects.create(
            owner=self.user_a, project=self.project_a1, source=self.source_a1, text="Logo"
        )
        self.question_a1 = Question.objects.create(
            owner=self.user_a, project=self.project_a1, point=self.point_a1, text="Budget?"
        )
        self.brief_a1 = Brief.objects.create(
            owner=self.user_a, project=self.project_a1, version=1, content={"goal": "Logo"}
        )
        self.change_a1 = Change.objects.create(
            owner=self.user_a,
            project=self.project_a1,
            base_brief=self.brief_a1,
            source=self.source_a1,
            summary="Add menu card",
        )

    def test_signed_out_requests_rejected_with_401(self):
        endpoints = [
            ("get", "/api/v1/projects/"),
            ("post", "/api/v1/projects/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/"),
            ("get", "/api/v1/chats/"),
            ("post", "/api/v1/chats/"),
            ("get", f"/api/v1/chats/{self.chat_a_unassigned.id}/messages/"),
            ("post", f"/api/v1/chats/{self.chat_a_unassigned.id}/messages/"),
            ("post", f"/api/v1/chats/{self.chat_a_unassigned.id}/suggest-project/"),
            ("post", f"/api/v1/chats/{self.chat_a_unassigned.id}/assign-project/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/changes/"),
            ("post", f"/api/v1/projects/{self.project_a1.id}/changes/"),
            ("patch", f"/api/v1/projects/{self.project_a1.id}/changes/{self.change_a1.id}/"),
            ("post", f"/api/v1/projects/{self.project_a1.id}/changes/{self.change_a1.id}/approve/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/status/"),
            ("post", f"/api/v1/projects/{self.project_a1.id}/files/pdf/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/questions/export-pdf/"),
        ]
        for method, url in endpoints:
            res = getattr(self.client, method)(url)
            self.assertEqual(res.status_code, 401, f"Expected 401 for {method.upper()} {url}")

    def test_user_b_gets_404_on_all_user_a_routes_including_unassigned_chats(self):
        self.client.force_authenticate(user=self.user_b)

        for chat in (self.chat_a_proj, self.chat_a_unassigned):
            self.assertEqual(self.client.get(f"/api/v1/chats/{chat.id}/messages/").status_code, 404)
            self.assertEqual(self.client.post(f"/api/v1/chats/{chat.id}/messages/", {"content": "hi"}, format="json").status_code, 404)
            self.assertEqual(self.client.post(f"/api/v1/chats/{chat.id}/suggest-project/", {}, format="json").status_code, 404)
            self.assertEqual(
                self.client.post(
                    f"/api/v1/chats/{chat.id}/assign-project/",
                    {"project_id": str(self.project_b1.id), "confirm": True},
                    format="json",
                ).status_code,
                404,
            )

        for method, url in (
            ("get", f"/api/v1/projects/{self.project_a1.id}/"),
            ("patch", f"/api/v1/projects/{self.project_a1.id}/"),
            ("delete", f"/api/v1/projects/{self.project_a1.id}/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/chats/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/sources/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/changes/"),
            ("patch", f"/api/v1/projects/{self.project_a1.id}/changes/{self.change_a1.id}/"),
            ("post", f"/api/v1/projects/{self.project_a1.id}/changes/{self.change_a1.id}/approve/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/status/"),
            ("post", f"/api/v1/projects/{self.project_a1.id}/files/pdf/"),
            ("get", f"/api/v1/projects/{self.project_a1.id}/questions/export-pdf/"),
        ):
            self.assertEqual(getattr(self.client, method)(url).status_code, 404, f"Expected 404 for {url}")

    def test_cross_user_chat_assign_is_blocked_both_directions(self):
        # User A cannot assign their own chat to User B's project
        self.client.force_authenticate(user=self.user_a)
        res1 = self.client.post(
            f"/api/v1/chats/{self.chat_a_unassigned.id}/assign-project/",
            {"project_id": str(self.project_b1.id), "confirm": True},
            format="json",
        )
        self.assertEqual(res1.status_code, 404)

        # User A cannot assign User B's chat to User A's project
        res2 = self.client.post(
            f"/api/v1/chats/{self.chat_b_unassigned.id}/assign-project/",
            {"project_id": str(self.project_a1.id), "confirm": True},
            format="json",
        )
        self.assertEqual(res2.status_code, 404)

    def test_project_scoped_helpers_block_cross_project_access_even_for_same_owner(self):
        for fn, obj in (
            (get_owned_source_or_404, self.source_a1),
            (get_owned_point_or_404, self.point_a1),
            (get_owned_question_or_404, self.question_a1),
            (get_owned_brief_or_404, self.brief_a1),
            (get_owned_change_or_404, self.change_a1),
        ):
            self.assertEqual(fn(self.user_a, self.project_a1, obj.id).id, obj.id)
            with self.assertRaises(Http404):
                fn(self.user_a, self.project_a2, obj.id)
            with self.assertRaises(Http404):
                fn(self.user_b, self.project_a1, obj.id)

    def test_body_ids_must_belong_to_same_user_and_same_project(self):
        self.client.force_authenticate(user=self.user_a)

        # Change ID from project_a1 cannot be accessed under project_a2's URL
        self.assertEqual(
            self.client.patch(
                f"/api/v1/projects/{self.project_a2.id}/changes/{self.change_a1.id}/",
                {},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/projects/{self.project_a2.id}/changes/{self.change_a1.id}/approve/",
                {},
                format="json",
            ).status_code,
            404,
        )

        # base_brief_id or source_id from project_a1 rejected when sent in body for project_a2
        self.assertEqual(
            self.client.post(
                f"/api/v1/projects/{self.project_a2.id}/changes/",
                {"base_brief_id": str(self.brief_a1.id)},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/projects/{self.project_a2.id}/changes/",
                {"source_id": str(self.source_a1.id)},
                format="json",
            ).status_code,
            404,
        )

    def test_spoofed_owner_and_project_id_in_body_are_ignored(self):
        self.client.force_authenticate(user=self.user_a)
        res = self.client.post(
            "/api/v1/projects/",
            {
                "name": "Legit Project",
                "project_type": "software",
                "owner": str(self.user_b.id),
                "owner_id": str(self.user_b.id),
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        created_project = Project.objects.get(id=res.json()["id"])
        self.assertEqual(created_project.owner_id, self.user_a.id)

        # Spoofed project_id in message body cannot override chat's project
        msg_res = self.client.post(
            f"/api/v1/chats/{self.chat_a_proj.id}/messages/",
            {"content": "Hello", "project_id": str(self.project_a2.id)},
            format="json",
        )
        self.assertEqual(msg_res.status_code, 201)
        self.assertEqual(msg_res.json()["project_id"], str(self.project_a1.id))

    def test_listing_one_project_never_returns_another_projects_data(self):
        self.client.force_authenticate(user=self.user_a)
        Source.objects.create(
            owner=self.user_a, project=self.project_a2, raw_text="Portfolio site spec"
        )
        res = self.client.get(f"/api/v1/projects/{self.project_a1.id}/sources/")
        self.assertEqual(res.status_code, 200)
        texts = [item["raw_text"] for item in res.json()]
        self.assertEqual(texts, ["Cake shop logo"])


class Stage6EndToEndSmokeTest(TestCase):
    """End-to-end smoke test using test data only (no real Supabase or Gemini calls)."""

    @patch(
        "changes.views.compare_message_with_agreed_brief",
        return_value=[
            {
                "change_type": "added",
                "summary": "Menu card design",
                "quote": "Can you also do a menu card?",
            }
        ],
    )
    def test_full_shridhar_workflow_end_to_end(self, _mock_ai):
        client = APIClient()
        user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="priya@example.com",
            display_name="Priya Nair",
        )
        client.force_authenticate(user=user)

        # 1. Create project
        proj_res = client.post(
            "/api/v1/projects/",
            {
                "name": "Cake Shop Logo",
                "client_name": "Meera's Bakery",
                "project_type": ProjectType.GRAPHIC_DESIGN,
            },
            format="json",
        )
        self.assertEqual(proj_res.status_code, 201)
        project_id = proj_res.json()["id"]
        project = Project.objects.get(id=project_id)

        # 2. Create unassigned chat, add message, then confirm moving it to project
        chat_res = client.post("/api/v1/chats/", {"title": "Initial request"}, format="json")
        self.assertEqual(chat_res.status_code, 201)
        chat_id = chat_res.json()["id"]

        msg_res = client.post(
            f"/api/v1/chats/{chat_id}/messages/",
            {"content": "Design a simple, modern logo for my cake shop soon."},
            format="json",
        )
        self.assertEqual(msg_res.status_code, 201)

        assign_res = client.post(
            f"/api/v1/chats/{chat_id}/assign-project/",
            {"project_id": project_id, "confirm": True},
            format="json",
        )
        self.assertEqual(assign_res.status_code, 200)

        # 3. Import a .txt file source
        txt_upload = SimpleUploadedFile(
            "notes.txt",
            b"Need it by 20 January, PNG is fine, budget INR 3000.",
            content_type="text/plain",
        )
        upload_res = client.post(
            f"/api/v1/projects/{project_id}/files/pdf/",
            {"file": txt_upload},
            format="multipart",
        )
        self.assertEqual(upload_res.status_code, 201)

        # 4. Seed agreed brief v1 + saved question, then detect & approve a change into v2
        create_brief_version(
            user,
            project,
            {"goal": "Cake shop logo", "deliverables": ["Cake shop logo"]},
            mark_agreed=True,
        )
        Question.objects.create(
            owner=user,
            project=project,
            priority=QuestionPriority.PRICE_DEADLINE,
            text="Confirm final budget (e.g. ₹3,000)?",
        )

        chg_res = client.post(
            f"/api/v1/projects/{project_id}/changes/",
            {"raw_text": "Can you also do a menu card?"},
            format="json",
        )
        self.assertEqual(chg_res.status_code, 201)
        change_id = chg_res.json()["changes"][0]["id"]

        patch_chg = client.patch(
            f"/api/v1/projects/{project_id}/changes/{change_id}/",
            {"estimated_hours": "4.00", "estimated_charge": "4800.00"},
            format="json",
        )
        self.assertEqual(patch_chg.status_code, 200)

        approve_res = client.post(
            f"/api/v1/projects/{project_id}/changes/{change_id}/approve/",
            {},
            format="json",
        )
        self.assertEqual(approve_res.status_code, 200)
        self.assertEqual(approve_res.json()["new_brief_version"], 2)

        # 5. Update task status & export questions PDF
        task_res = client.patch(
            f"/api/v1/projects/{project_id}/status/",
            {"title": "Logo concept", "status": "in_progress"},
            format="json",
        )
        self.assertEqual(task_res.status_code, 200)

        pdf_res = client.get(f"/api/v1/projects/{project_id}/questions/export-pdf/")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertTrue(pdf_res.content.startswith(b"%PDF-"))

        # 6. Delete project cleanly
        del_res = client.delete(
            f"/api/v1/projects/{project_id}/",
            {"confirm": True},
            format="json",
        )
        self.assertEqual(del_res.status_code, 204)
        self.assertFalse(Project.objects.filter(id=project_id).exists())
        self.assertEqual(ProjectTask.objects.filter(project_id=project_id).count(), 0)


class ProfileExpandedFieldsTests(TestCase):
    def setUp(self):
        self.user = AppUser.objects.create(
            supabase_user_id=uuid.uuid4(),
            email="shourya-profile@example.com",
            display_name="Priya",
        )

    def test_existing_profile_with_only_skills_keeps_working(self):
        profile = Profile.objects.create(
            user=self.user,
            skills=["Logo design", "Brand identity"],
        )
        profile.refresh_from_db()
        self.assertEqual(profile.skills, ["Logo design", "Brand identity"])
        self.assertEqual(profile.headline, "")
        self.assertEqual(profile.about, "")
        self.assertEqual(profile.skill_items, [])
        self.assertEqual(profile.working_days, [])
        self.assertEqual(profile.breaks, [])

    def test_expanded_profile_fields_save_and_load(self):
        profile = Profile.objects.create(
            user=self.user,
            skills=["Next.js", "Logo design"],
            headline="Full-stack & Brand Designer",
            about="Building clean web apps and brand systems.",
            skill_items=[{"name": "Next.js", "level": "expert"}],
            languages=[{"name": "English", "fluency": "fluent"}],
            portfolio=[{"title": "Cake Shop", "role": "Designer", "description": "Logo", "skills": ["Logo design"]}],
            experience=[{"role": "Freelancer", "company": "Self", "duration": "2023-2026", "description": "Design"}],
            education=[{"degree": "B.Des", "institution": "VIT", "year": "2025"}],
            certificates=[{"name": "UI Design", "issuer": "Coursera", "year": "2024"}],
            packages=[{"name": "Starter Logo", "price": "5000", "delivery_days": "5", "revisions": "2"}],
            time_zone="Asia/Kolkata",
            working_days=["mon", "tue", "wed", "thu", "fri"],
            start_time="10:00",
            end_time="18:00",
            breaks=[{"start": "13:00", "end": "14:00", "label": "Lunch"}],
        )
        profile.refresh_from_db()
        self.assertEqual(profile.headline, "Full-stack & Brand Designer")
        self.assertEqual(profile.time_zone, "Asia/Kolkata")
        self.assertEqual(profile.start_time, "10:00")
        self.assertEqual(profile.end_time, "18:00")
        self.assertEqual(len(profile.packages), 1)
        self.assertEqual(len(profile.breaks), 1)

