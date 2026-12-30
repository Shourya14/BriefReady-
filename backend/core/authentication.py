import uuid
from functools import lru_cache

import jwt
from django.conf import settings
from jwt import PyJWKClient
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import AppUser


@lru_cache(maxsize=2)
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


class SupabaseJWTAuthentication(BaseAuthentication):
    """Verify Supabase Auth JWTs on every API request.

    Supports:
    - Asymmetric signing keys (RS256 / ES256) via Supabase JWKS URL (recommended).
    - Optional legacy HS256 secret when SUPABASE_JWT_SECRET is explicitly set.
    """

    def authenticate_header(self, request) -> str:
        return 'Bearer realm="api"'

    def authenticate(self, request):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return None

        parts = auth_header.split(" ")
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationFailed("Invalid Authorization header. Expected 'Bearer <token>'.")

        token = parts[1].strip()
        if not token:
            raise AuthenticationFailed("Empty bearer token.")

        payload = self._decode_token(token)
        supabase_sub = payload.get("sub")
        if not supabase_sub:
            raise AuthenticationFailed("Token missing 'sub' claim.")

        try:
            supabase_user_id = uuid.UUID(str(supabase_sub))
        except ValueError as exc:
            raise AuthenticationFailed("Token 'sub' claim is not a valid UUID.") from exc

        email = payload.get("email") or f"{supabase_user_id}@placeholder.local"
        user_metadata = payload.get("user_metadata") or {}
        display_name = (
            user_metadata.get("full_name")
            or user_metadata.get("name")
            or email.split("@")[0]
        )
        avatar_url = user_metadata.get("avatar_url") or user_metadata.get("picture") or ""

        user, _ = AppUser.objects.get_or_create(
            supabase_user_id=supabase_user_id,
            defaults={
                "email": email,
                "display_name": display_name,
                "avatar_url": avatar_url,
            },
        )
        return (user, token)

    def _decode_token(self, token: str) -> dict:
        jwks_url = settings.SUPABASE_JWKS_URL
        legacy_secret = settings.SUPABASE_JWT_SECRET
        supabase_url = (settings.SUPABASE_URL or "").strip().rstrip("/")

        if not supabase_url or "YOUR_PROJECT_REF" in supabase_url:
            raise AuthenticationFailed(
                "Supabase issuer verification is not configured on the backend. "
                "Set SUPABASE_URL in backend/.env."
            )

        expected_issuer = f"{supabase_url}/auth/v1"
        decode_options = {
            "require": ["exp", "sub", "aud", "iss"],
            "verify_aud": True,
            "verify_iss": True,
        }

        try:
            header = jwt.get_unverified_header(token)
            alg = header.get("alg", "")
        except jwt.InvalidTokenError as exc:
            raise AuthenticationFailed(f"Malformed token: {exc}") from exc

        try:
            if alg in ("RS256", "ES256") and jwks_url:
                signing_key = _get_jwks_client(jwks_url).get_signing_key_from_jwt(token)
                return jwt.decode(
                    token,
                    signing_key.key,
                    algorithms=[alg],
                    audience="authenticated",
                    issuer=expected_issuer,
                    options=decode_options,
                )

            if alg == "HS256" and legacy_secret:
                return jwt.decode(
                    token,
                    legacy_secret,
                    algorithms=["HS256"],
                    audience="authenticated",
                    issuer=expected_issuer,
                    options=decode_options,
                )
        except jwt.ExpiredSignatureError as exc:
            raise AuthenticationFailed("Token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise AuthenticationFailed(f"Invalid token: {exc}") from exc
        except Exception as exc:
            raise AuthenticationFailed(f"Authentication error: {exc}") from exc

        raise AuthenticationFailed(
            "Supabase JWT verification is not configured on the backend. "
            "Set SUPABASE_URL (or SUPABASE_JWT_SECRET) in backend/.env."
        )
