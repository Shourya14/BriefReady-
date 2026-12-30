from django.contrib import admin

from .models import (
    AppUser,
    Brief,
    Change,
    Chat,
    Message,
    Point,
    Profile,
    Project,
    Question,
    Source,
)

for model in (AppUser, Profile, Project, Chat, Message, Source, Point, Question, Brief, Change):
    admin.site.register(model)
