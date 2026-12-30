from django.urls import path

from .views import ProfileMeView, ProfileParseView

urlpatterns = [
    path("profiles/me/", ProfileMeView.as_view(), name="profile-me"),
    path("profiles/parse/", ProfileParseView.as_view(), name="profile-parse"),
]
