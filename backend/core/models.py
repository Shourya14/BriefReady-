import uuid

from django.core.exceptions import ValidationError
from django.db import models


class ProjectType(models.TextChoices):
    SOFTWARE = "software", "Software"
    HARDWARE = "hardware", "Hardware / Electronics"
    MECHANICAL = "mechanical", "Mechanical"
    GRAPHIC_DESIGN = "graphic_design", "Graphic design"
    MARKETING = "marketing", "Marketing"
    CONTENT = "content", "Content"
    OTHER = "other", "Other"


class ProjectStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    AGREED = "agreed", "Agreed"
    COMPLETED = "completed", "Completed"
    ARCHIVED = "archived", "Archived"


class RateType(models.TextChoices):
    HOURLY = "hourly", "Hourly"
    DELIVERABLE = "deliverable", "Per deliverable"


class MessageRole(models.TextChoices):
    USER = "user", "User"
    ASSISTANT = "assistant", "Assistant"
    SYSTEM = "system", "System"


class SourceType(models.TextChoices):
    PASTE = "paste", "Paste"
    CHAT = "chat", "Chat"
    PDF = "pdf", "PDF"
    VOICE = "voice", "Voice"
    EXTENSION = "extension", "Browser extension"


class PointCategory(models.TextChoices):
    DELIVERABLE = "deliverable", "Deliverable"
    FEATURE = "feature", "Feature"
    CONSTRAINT = "constraint", "Constraint"
    DEADLINE = "deadline", "Deadline"
    BUDGET = "budget", "Budget"
    RESPONSIBILITY = "responsibility", "Responsibility"
    CONTEXT = "context", "Context"
    AUDIENCE = "audience", "Audience"
    OTHER = "other", "Other"


class PointLabel(models.TextChoices):
    CONFIRMED = "confirmed", "Confirmed"
    UNCLEAR = "unclear", "Unclear"
    MISSING = "missing", "Missing"


class EditedBy(models.TextChoices):
    AI = "ai", "AI"
    USER = "user", "User"


class QuestionPriority(models.TextChoices):
    PRICE_DEADLINE = "price_deadline", "Price or deadline"
    SCOPE = "scope", "Scope"
    STYLE = "style", "Style"


class QuestionStatus(models.TextChoices):
    OPEN = "open", "Open"
    ANSWERED = "answered", "Answered"
    DISMISSED = "dismissed", "Dismissed"


class ChangeType(models.TextChoices):
    ADDED = "added", "Added"
    CHANGED = "changed", "Changed"
    REMOVED = "removed", "Removed"
    CONFLICT = "conflict", "Conflict"


class ApprovalStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class TaskStatus(models.TextChoices):
    NOT_STARTED = "not_started", "Not started"
    IN_PROGRESS = "in_progress", "In progress"
    WAITING_FOR_CLIENT = "waiting_for_client", "Waiting for client"
    DONE = "done", "Done"


class AppUser(models.Model):
    """App user synced from Supabase Auth (table: users).

    Kept separate from django.contrib.auth.User so Django Admin continues to
    work out of the box while Supabase Auth handles Google sign-in.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supabase_user_id = models.UUIDField(unique=True, db_index=True)
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=255, blank=True, default="")
    avatar_url = models.URLField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    def __str__(self) -> str:
        return self.email


class Profile(models.Model):
    """Freelancer profile shared across the user's projects (table: profiles)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        AppUser,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    skills = models.JSONField(default=list, blank=True)
    services = models.JSONField(default=list, blank=True)
    rate_type = models.CharField(
        max_length=20,
        choices=RateType.choices,
        default=RateType.HOURLY,
    )
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    min_project_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=10, default="INR")
    weekly_available_hours = models.PositiveIntegerField(null=True, blank=True)
    booked_dates = models.JSONField(default=list, blank=True)
    past_work = models.JSONField(default=list, blank=True)
    tools = models.JSONField(default=list, blank=True)
    reference_links = models.JSONField(default=dict, blank=True)
    # Expanded profile fields (all optional; existing skills list stays supported)
    headline = models.CharField(max_length=160, blank=True, default="")
    about = models.TextField(blank=True, default="")
    skill_items = models.JSONField(default=list, blank=True)
    languages = models.JSONField(default=list, blank=True)
    portfolio = models.JSONField(default=list, blank=True)
    experience = models.JSONField(default=list, blank=True)
    education = models.JSONField(default=list, blank=True)
    certificates = models.JSONField(default=list, blank=True)
    packages = models.JSONField(default=list, blank=True)
    time_zone = models.CharField(max_length=64, blank=True, default="")
    working_days = models.JSONField(default=list, blank=True)
    start_time = models.CharField(max_length=5, blank=True, default="")
    end_time = models.CharField(max_length=5, blank=True, default="")
    breaks = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "profiles"

    @property
    def owner_id(self):
        return self.user_id

    def __str__(self) -> str:
        return f"Profile<{self.user.email}>"


class Project(models.Model):
    """One client job; strictly isolates its own data (table: projects)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="projects",
    )
    name = models.CharField(max_length=255)
    client_name = models.CharField(max_length=255, blank=True, default="")
    project_type = models.CharField(
        max_length=32,
        choices=ProjectType.choices,
        default=ProjectType.OTHER,
    )
    status = models.CharField(
        max_length=20,
        choices=ProjectStatus.choices,
        default=ProjectStatus.DRAFT,
    )
    completeness_score = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "projects"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "status"]),
        ]

    def __str__(self) -> str:
        return self.name


class Chat(models.Model):
    """Conversation inside a project, or unassigned home chat (table: chats)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="chats",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="chats",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255, blank=True, default="New chat")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "chats"
        ordering = ["-updated_at"]

    def clean(self) -> None:
        if self.project_id and self.project.owner_id != self.owner_id:
            raise ValidationError("Chat owner must match project owner.")

    def __str__(self) -> str:
        return self.title


class Message(models.Model):
    """Individual message in a chat (table: messages)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    chat = models.ForeignKey(
        Chat,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="messages",
        null=True,
        blank=True,
    )
    role = models.CharField(max_length=16, choices=MessageRole.choices)
    content = models.TextField()
    action_type = models.CharField(max_length=40, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "messages"
        ordering = ["created_at"]

    def clean(self) -> None:
        if self.chat.owner_id != self.owner_id:
            raise ValidationError("Message owner must match chat owner.")
        if self.project_id != self.chat.project_id:
            raise ValidationError("Message project must match chat project.")

    def __str__(self) -> str:
        return f"{self.role}: {self.content[:40]}"


class Source(models.Model):
    """Original immutable client message or uploaded file (table: sources)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="sources",
    )
    source_type = models.CharField(
        max_length=20,
        choices=SourceType.choices,
        default=SourceType.PASTE,
    )
    title = models.CharField(max_length=255, blank=True, default="")
    raw_text = models.TextField(blank=True, default="")
    file_name = models.CharField(max_length=255, blank=True, default="")
    file_path = models.CharField(max_length=500, blank=True, default="")
    received_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sources"
        ordering = ["received_at"]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Source owner must match project owner.")

    def __str__(self) -> str:
        return self.title or f"{self.source_type} source"


class Point(models.Model):
    """Extracted requirement point with quote verification (table: points)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="points",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="points",
    )
    source = models.ForeignKey(
        Source,
        on_delete=models.SET_NULL,
        related_name="points",
        null=True,
        blank=True,
    )
    category = models.CharField(
        max_length=24,
        choices=PointCategory.choices,
        default=PointCategory.OTHER,
    )
    label = models.CharField(
        max_length=16,
        choices=PointLabel.choices,
        default=PointLabel.UNCLEAR,
    )
    text = models.TextField()
    quote = models.TextField(blank=True, default="")
    quote_verified = models.BooleanField(default=False)
    flagged = models.BooleanField(default=False)
    edited_by = models.CharField(
        max_length=10,
        choices=EditedBy.choices,
        default=EditedBy.AI,
    )
    checklist_key = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "points"
        ordering = ["created_at"]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Point owner must match project owner.")
        if self.source_id and self.source.project_id != self.project_id:
            raise ValidationError("Point source must belong to the same project.")

    def __str__(self) -> str:
        return f"[{self.label}] {self.text[:40]}"


class Question(models.Model):
    """Ranked clarification question for the client (table: questions)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    point = models.ForeignKey(
        Point,
        on_delete=models.SET_NULL,
        related_name="questions",
        null=True,
        blank=True,
    )
    text = models.TextField()
    priority = models.CharField(
        max_length=24,
        choices=QuestionPriority.choices,
        default=QuestionPriority.SCOPE,
    )
    category = models.CharField(max_length=64, blank=True, default="")
    answer = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16,
        choices=QuestionStatus.choices,
        default=QuestionStatus.OPEN,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "questions"
        ordering = ["priority", "created_at"]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Question owner must match project owner.")
        if self.point_id and self.point.project_id != self.project_id:
            raise ValidationError("Question point must belong to the same project.")

    def __str__(self) -> str:
        return self.text[:50]


class Brief(models.Model):
    """Versioned project brief; locked once agreed (table: briefs).

    Task statuses for the Status tab can live inside content["tasks"] until
    a dedicated table migration is added by Shridhar.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="briefs",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="briefs",
    )
    version = models.PositiveIntegerField(default=1)
    content = models.JSONField(default=dict, blank=True)
    is_agreed = models.BooleanField(default=False)
    agreed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "briefs"
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "version"],
                name="unique_brief_version_per_project",
            ),
        ]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Brief owner must match project owner.")

    def __str__(self) -> str:
        return f"{self.project.name} v{self.version}"


class Change(models.Model):
    """Detected scope change compared against an agreed brief (table: changes)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="changes",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="changes",
    )
    base_brief = models.ForeignKey(
        Brief,
        on_delete=models.SET_NULL,
        related_name="changes_against",
        null=True,
        blank=True,
    )
    source = models.ForeignKey(
        Source,
        on_delete=models.SET_NULL,
        related_name="changes",
        null=True,
        blank=True,
    )
    change_type = models.CharField(
        max_length=16,
        choices=ChangeType.choices,
        default=ChangeType.ADDED,
    )
    summary = models.TextField()
    quote = models.TextField(blank=True, default="")
    estimated_hours = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    estimated_charge = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    approval_status = models.CharField(
        max_length=16,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    resulting_brief = models.ForeignKey(
        Brief,
        on_delete=models.SET_NULL,
        related_name="created_by_changes",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "changes"
        ordering = ["-created_at"]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Change owner must match project owner.")
        if self.base_brief_id and self.base_brief.project_id != self.project_id:
            raise ValidationError("Base brief must belong to the same project.")
        if self.source_id and self.source.project_id != self.project_id:
            raise ValidationError("Change source must belong to the same project.")
        if self.resulting_brief_id and self.resulting_brief.project_id != self.project_id:
            raise ValidationError("Resulting brief must belong to the same project.")

    def __str__(self) -> str:
        return f"[{self.change_type}] {self.summary[:40]}"


class ProjectTask(models.Model):
    """Deliverable/task progress for the Status tab (table: project_tasks)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    brief = models.ForeignKey(
        Brief,
        on_delete=models.SET_NULL,
        related_name="tasks",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=255)
    status = models.CharField(
        max_length=24,
        choices=TaskStatus.choices,
        default=TaskStatus.NOT_STARTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "project_tasks"
        ordering = ["created_at"]

    def clean(self) -> None:
        if self.project.owner_id != self.owner_id:
            raise ValidationError("Task owner must match project owner.")
        if self.brief_id and self.brief.project_id != self.project_id:
            raise ValidationError("Task brief must belong to the same project.")

    def __str__(self) -> str:
        return f"[{self.status}] {self.title}"
