from rest_framework import serializers

from core.models import ApprovalStatus, Change, ChangeType, ProjectTask, TaskStatus


class ChangeSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(read_only=True)
    base_brief_id = serializers.UUIDField(read_only=True, allow_null=True)
    source_id = serializers.UUIDField(read_only=True, allow_null=True)
    resulting_brief_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = Change
        fields = [
            "id",
            "project_id",
            "base_brief_id",
            "source_id",
            "change_type",
            "summary",
            "quote",
            "estimated_hours",
            "estimated_charge",
            "approval_status",
            "resulting_brief_id",
            "created_at",
        ]


class ChangeDetectSerializer(serializers.Serializer):
    base_brief_id = serializers.UUIDField(required=False)
    source_id = serializers.UUIDField(required=False)
    raw_text = serializers.CharField(required=False, allow_blank=False)

    def validate(self, attrs):
        if not attrs.get("source_id") and not (attrs.get("raw_text") or "").strip():
            raise serializers.ValidationError(
                "Provide either 'source_id' or 'raw_text' to check for changes."
            )
        return attrs


class ChangeUpdateSerializer(serializers.ModelSerializer):
    change_type = serializers.ChoiceField(choices=ChangeType.choices, required=False)
    approval_status = serializers.ChoiceField(choices=ApprovalStatus.choices, required=False)

    class Meta:
        model = Change
        fields = ["change_type", "summary", "estimated_hours", "estimated_charge", "approval_status"]


ALLOWED_TARGET_FIELDS = (
    "goal",
    "deliverables",
    "deadline",
    "price",
    "revisions",
    "done_tests",
    "open_points",
)


class ChangeApproveSerializer(serializers.Serializer):
    updated_content = serializers.DictField(required=False)
    target_field = serializers.ChoiceField(choices=ALLOWED_TARGET_FIELDS, required=False, allow_blank=True)
    target_index = serializers.IntegerField(required=False, min_value=0)


class ProjectTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectTask
        fields = ["id", "title", "status", "brief_id", "created_at", "updated_at"]
        read_only_fields = ["id", "brief_id", "created_at", "updated_at"]


class TaskStatusPatchSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=False)
    title = serializers.CharField(required=False, max_length=255)
    status = serializers.ChoiceField(choices=TaskStatus.choices)

    def validate(self, attrs):
        if not attrs.get("task_id") and not (attrs.get("title") or "").strip():
            raise serializers.ValidationError(
                "Provide 'task_id' to update a task, or 'title' to create a new task."
            )
        return attrs
