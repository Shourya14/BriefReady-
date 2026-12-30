from django.conf import settings
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthView(APIView):
    """Public health check. Never exposes secret values."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "briefready-backend",
                "database": settings.DATABASE_ENGINE_LABEL,
                "supabase_configured": bool(
                    settings.SUPABASE_JWKS_URL or settings.SUPABASE_JWT_SECRET
                ),
                "gemini_configured": bool(settings.GEMINI_API_KEY),
                "gemini_model": settings.GEMINI_MODEL,
            }
        )


class MeView(APIView):
    """Verify the signed-in user via Supabase JWT and return their account."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                "id": str(user.id),
                "supabase_user_id": str(user.supabase_user_id),
                "email": user.email,
                "display_name": user.display_name,
                "avatar_url": user.avatar_url,
            }
        )
