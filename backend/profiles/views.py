from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.permissions import stub_response


class ProfileMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return stub_response("Get profile", "Shourya (backend/profiles)")

    def put(self, request):
        return stub_response("Update profile", "Shourya (backend/profiles)")


class ProfileParseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return stub_response("Parse profile text with AI", "Shourya / Om (backend/profiles)")
