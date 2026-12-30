from django.urls import path

from .views import PdfUploadView, QuestionsExportPdfView

urlpatterns = [
    path("projects/<uuid:project_id>/files/pdf/", PdfUploadView.as_view(), name="pdf-upload"),
    path(
        "projects/<uuid:project_id>/questions/export-pdf/",
        QuestionsExportPdfView.as_view(),
        name="questions-export-pdf",
    ),
]
