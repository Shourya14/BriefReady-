from rest_framework import serializers

from core.models import Chat, Message, MessageRole, Project, Source


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "client_name",
            "project_type",
            "status",
            "completeness_score",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "completeness_score", "created_at", "updated_at"]

    def validate_name(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Project name cannot be empty.")
        return cleaned


class ChatSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = Chat
        fields = ["id", "project_id", "title", "created_at", "updated_at"]
        read_only_fields = ["id", "project_id", "created_at", "updated_at"]

    def validate_title(self, value: str) -> str:
        cleaned = value.strip()
        return cleaned or "New chat"


class MessageSerializer(serializers.ModelSerializer):
    chat_id = serializers.UUIDField(read_only=True)
    project_id = serializers.UUIDField(read_only=True, allow_null=True)
    role = serializers.ChoiceField(
        choices=MessageRole.choices,
        default=MessageRole.USER,
    )

    class Meta:
        model = Message
        fields = [
            "id",
            "chat_id",
            "project_id",
            "role",
            "content",
            "action_type",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["id", "chat_id", "project_id", "created_at"]

    def validate_content(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Message content cannot be empty.")
        return value


class SourceSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Source
        fields = [
            "id",
            "project_id",
            "source_type",
            "title",
            "raw_text",
            "file_name",
            "received_at",
        ]
        read_only_fields = ["id", "project_id", "received_at"]

    def validate_raw_text(self, value):
        if not isinstance(value, str) or not value.strip():
            raise serializers.ValidationError("raw_text is required and cannot be blank.")
        return value

    def validate_raw_text(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Source raw_text cannot be empty.")
        return value


class AssignProjectSerializer(serializers.Serializer):
    project_id = serializers.UUIDField()
    confirm = serializers.BooleanField(default=False)

    def validate_confirm(self, value: bool) -> bool:
        if value is not True:
            raise serializers.ValidationError(
                "Explicit user confirmation (confirm: true) is required to move a chat to a project."
            )
        return value


class DeleteProjectSerializer(serializers.Serializer):
    confirm = serializers.BooleanField(default=False)

    def validate_confirm(self, value: bool) -> bool:
        if value is not True:
            raise serializers.ValidationError(
                "Explicit user confirmation (confirm: true) is required to delete a project."
            )
        return value


class SuggestProjectSerializer(serializers.Serializer):
    message = serializers.CharField(allow_blank=False)

    def validate_message(self, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Message cannot be empty.")
        return cleaned
