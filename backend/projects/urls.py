from django.urls import path

from .views import (
    ChatAssignProjectView,
    ChatMessageListCreateView,
    ChatSuggestProjectView,
    ProjectChatListCreateView,
    ProjectDetailView,
    ProjectListCreateView,
    ProjectSourceListCreateView,
    UnassignedChatListCreateView,
)

urlpatterns = [
    path("projects/", ProjectListCreateView.as_view(), name="projects-list-create"),
    path("projects/<uuid:project_id>/", ProjectDetailView.as_view(), name="project-detail"),
    path("projects/<uuid:project_id>/chats/", ProjectChatListCreateView.as_view(), name="project-chats"),
    path("projects/<uuid:project_id>/sources/", ProjectSourceListCreateView.as_view(), name="project-sources"),
    path("chats/", UnassignedChatListCreateView.as_view(), name="unassigned-chats"),
    path("chats/<uuid:chat_id>/messages/", ChatMessageListCreateView.as_view(), name="chat-messages"),
    path("chats/<uuid:chat_id>/suggest-project/", ChatSuggestProjectView.as_view(), name="chat-suggest-project"),
    path("chats/<uuid:chat_id>/assign-project/", ChatAssignProjectView.as_view(), name="chat-assign-project"),
]
