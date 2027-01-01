"""Pydantic schemas for structured brief content (Owner: Om)."""

from pydantic import BaseModel, ConfigDict, Field


class BriefContent(BaseModel):
    model_config = ConfigDict(extra="allow")

    goal: str = "To be confirmed"
    deliverables: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    materials: list[str] = Field(default_factory=list)
    deadline: str = "To be confirmed"
    price: str = "To be confirmed"
    revisions: str = "To be confirmed"
    done_tests: list[str] = Field(default_factory=list)
    open_points: list[str] = Field(default_factory=list)
    workflow_steps: list[str] = Field(default_factory=list)
