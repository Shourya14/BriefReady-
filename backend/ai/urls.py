from django.urls import path

from .views import AnalyzeRequestView, ProjectFitView, PromiseCheckView, StatusDraftView

urlpatterns = [
    path("projects/<uuid:project_id>/analyze/", AnalyzeRequestView.as_view(), name="project-analyze"),
    path("projects/<uuid:project_id>/fit/", ProjectFitView.as_view(), name="project-fit"),
    path("projects/<uuid:project_id>/promise-check/", PromiseCheckView.as_view(), name="project-promise-check"),
    path("projects/<uuid:project_id>/status-draft/", StatusDraftView.as_view(), name="project-status-draft"),
]
