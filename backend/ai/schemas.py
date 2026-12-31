"""Pydantic schemas for structured AI outputs (Owner: Om).

Model name is always read from `django.conf.settings.GEMINI_MODEL`.
"""

from typing import Literal

from pydantic import BaseModel, Field


class ExtractedPoint(BaseModel):
    category: Literal[
        "deliverable",
        "feature",
        "constraint",
        "deadline",
        "budget",
        "responsibility",
        "context",
        "audience",
        "other",
    ]
    label: Literal["confirmed", "unclear", "missing"]
    text: str
    quote: str = ""
    checklist_key: str = ""


class AnalysisResult(BaseModel):
    points: list[ExtractedPoint] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)


class PromiseFlag(BaseModel):
    phrase: str
    reason: str


class PromiseCheckResult(BaseModel):
    flags: list[PromiseFlag] = Field(default_factory=list)
