import datetime
import uuid

import jwt
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import AppUser, Chat, Message, MessageRole, Point, Project, ProjectType, Source
from .permissions import get_owned_chat_or_404, get_owned_project_or_404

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

    def test_owner_hits_chat_stubs_with_501(self):
        self.client.force_authenticate(user=self.user_a)
        self.assertEqual(self.client.get("/api/v1/chats/").status_code, 501)
        self.assertEqual(self.client.post("/api/v1/chats/").status_code, 501)
        self.assertEqual(self.client.get(f"/api/v1/chats/{self.chat_a.id}/messages/").status_code, 501)
        self.assertEqual(self.client.post(f"/api/v1/chats/{self.chat_a.id}/messages/").status_code, 501)
        self.assertEqual(
            self.client.post(f"/api/v1/chats/{self.chat_a.id}/suggest-project/").status_code, 501
        )
        self.assertEqual(
            self.client.post(f"/api/v1/chats/{self.chat_a.id}/assign-project/").status_code, 501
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
