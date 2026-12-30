from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("core.urls")),
    path("api/v1/", include("profiles.urls")),
    path("api/v1/", include("projects.urls")),
    path("api/v1/", include("ai.urls")),
    path("api/v1/", include("briefs.urls")),
    path("api/v1/", include("changes.urls")),
    path("api/v1/", include("files.urls")),
]
