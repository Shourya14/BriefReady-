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


class ExtractedStringItem(BaseModel):
    value: str
    quote: str = ""


class ExtractedRateType(BaseModel):
    value: Literal["hourly", "deliverable"]
    quote: str = ""


class ExtractedDecimalValue(BaseModel):
    value: float
    quote: str = ""


class ExtractedIntValue(BaseModel):
    value: int
    quote: str = ""


class ExtractedCurrency(BaseModel):
    value: str
    quote: str = ""


class ProfileParseExtraction(BaseModel):
    skills: list[ExtractedStringItem] = Field(default_factory=list)
    services: list[ExtractedStringItem] = Field(default_factory=list)
    tools: list[ExtractedStringItem] = Field(default_factory=list)
    rate_type: ExtractedRateType | None = None
    hourly_rate: ExtractedDecimalValue | None = None
    min_project_price: ExtractedDecimalValue | None = None
    currency: ExtractedCurrency | None = None
    weekly_available_hours: ExtractedIntValue | None = None

