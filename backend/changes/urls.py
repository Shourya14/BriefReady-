from django.urls import path

from .views import ChangeApproveView, ChangeDetailView, ChangeListCreateView, ProjectStatusView

urlpatterns = [
    path("projects/<uuid:project_id>/changes/", ChangeListCreateView.as_view(), name="project-changes"),
    path("projects/<uuid:project_id>/changes/<uuid:change_id>/", ChangeDetailView.as_view(), name="change-detail"),
    path("projects/<uuid:project_id>/changes/<uuid:change_id>/approve/", ChangeApproveView.as_view(), name="change-approve"),
    path("projects/<uuid:project_id>/status/", ProjectStatusView.as_view(), name="project-status"),
]
