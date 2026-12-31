from django.urls import path

from .views import (
    BriefAgreeView,
    BriefDetailView,
    BriefListCreateView,
    PointDetailView,
    PointListView,
    QuestionDetailView,
    QuestionGenerateView,
    QuestionListCreateView,
)

urlpatterns = [
    path("projects/<uuid:project_id>/points/", PointListView.as_view(), name="project-points"),
    path("projects/<uuid:project_id>/points/<uuid:point_id>/", PointDetailView.as_view(), name="point-detail"),
    path("projects/<uuid:project_id>/questions/", QuestionListCreateView.as_view(), name="project-questions"),
    path("projects/<uuid:project_id>/questions/generate/", QuestionGenerateView.as_view(), name="project-questions-generate"),
    path(
        "projects/<uuid:project_id>/questions/<uuid:question_id>/",
        QuestionDetailView.as_view(),
        name="question-detail",
    ),
    path("projects/<uuid:project_id>/briefs/", BriefListCreateView.as_view(), name="project-briefs"),
    path("projects/<uuid:project_id>/briefs/<uuid:brief_id>/", BriefDetailView.as_view(), name="brief-detail"),
    path("projects/<uuid:project_id>/briefs/<uuid:brief_id>/agree/", BriefAgreeView.as_view(), name="brief-agree"),
]
