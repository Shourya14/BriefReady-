from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Profile
from core.permissions import stub_response

from .serializers import ProfileSerializer


class ProfileMeView(APIView):
    """Read or update only the authenticated user's own freelancer profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ProfileParseView(APIView):
    """Parse pasted profile text into structured profile fields."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        raw_text = (request.data or {}).get("raw_text", "")
        if not isinstance(raw_text, str) or not raw_text.strip():
            return Response(
                {"detail": "raw_text is required and cannot be blank."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        import os
        import json
        import re

        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if api_key:
            try:
                from google import genai
                client = genai.Client(api_key=api_key)
                model = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
                prompt = (
                    "Extract freelancer profile fields from any unstructured text, Fiverr/Upwork copy-paste, "
                    "or screenshot OCR text as JSON with keys: "
                    "headline (string — use title, role, or name+role if headline is not explicitly labeled), "
                    "about (string), skills (list of strings), "
                    "services (list of strings — include any gigs or offerings), tools (list of strings), "
                    "hourly_rate (number or null), min_project_price (number or null), "
                    "currency (string like INR or USD), weekly_available_hours (int or null). "
                    "Return ONLY valid JSON.\n\nText:\n" + raw_text[:6000]
                )
                resp = client.models.generate_content(model=model, contents=prompt)
                text = (resp.text or "").strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return Response(parsed, status=status.HTTP_200_OK)
            except Exception:
                pass

        # Deterministic fallback parser when Gemini is unavailable
        lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
        rate_match = re.search(r"(?:₹|rs\.?|inr|\$|usd)\s*([\d,]+)", raw_text, re.IGNORECASE)
        hours_match = re.search(r"(\d{1,2})\s*(?:hrs?|hours?)\s*(?:/|per)?\s*week", raw_text, re.IGNORECASE)
        currency = "USD" if ("$" in raw_text or "usd" in raw_text.lower()) else "INR"
        return Response(
            {
                "headline": lines[0][:160] if lines else "",
                "about": raw_text.strip()[:1000],
                "skills": [],
                "services": [],
                "tools": [],
                "hourly_rate": int(rate_match.group(1).replace(",", "")) if rate_match else None,
                "min_project_price": None,
                "currency": currency,
                "weekly_available_hours": int(hours_match.group(1)) if hours_match else None,
            },
            status=status.HTTP_200_OK,
        )
