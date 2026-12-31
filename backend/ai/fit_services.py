"""Deterministic project fit report calculation (Owner: Om)."""

from __future__ import annotations

import datetime
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from django.utils import timezone

from core.models import (
    Point,
    PointCategory,
    PointLabel,
    Profile,
    Project,
    ProjectType,
    Question,
    QuestionStatus,
)

from .services import calculate_completeness_score

CANNOT_ASSESS = "cannot_assess"

MONTH_MAP = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

CURRENCY_PATTERNS = [
    (r"₹", "INR"),
    (r"\brs\.?\b", "INR"),
    (r"\binr\b", "INR"),
    (r"\busd\b", "USD"),
    (r"\$", "USD"),
    (r"\beur\b", "EUR"),
    (r"€", "EUR"),
    (r"\bgbp\b", "GBP"),
    (r"£", "GBP"),
]

RANGE_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:-|–|—|\bto\b)\s*\d[\d,]*(?:\.\d+)?", re.IGNORECASE)


def _whole_word_match(needle: str, haystack: str) -> bool:
    needle = needle.strip().lower()
    if not needle:
        return False
    pattern = r"(?<!\w)" + re.escape(needle) + r"(?!\w)"
    return re.search(pattern, haystack.lower()) is not None


def _collect_resolved_texts(
    points: list[Point],
    answered_questions: list[Question],
    categories: tuple[str, ...],
    checklist_keys: tuple[str, ...],
) -> list[str]:
    point_by_id = {pt.id: pt for pt in points}
    texts: list[str] = []
    for q in answered_questions:
        ans = q.answer.strip()
        if not ans:
            continue
        linked = point_by_id.get(q.point_id) if q.point_id else None
        if q.category in categories or q.category in checklist_keys or (
            linked is not None and (linked.category in categories or linked.checklist_key in checklist_keys)
        ):
            texts.append(ans)
    for pt in points:
        if pt.label == PointLabel.CONFIRMED and (
            pt.category in categories or pt.checklist_key in checklist_keys
        ):
            if pt.text.strip():
                texts.append(pt.text.strip())
    return texts


def _assess_skills(
    project: Project,
    profile: Profile | None,
    points: list[Point],
    answered_questions: list[Question],
) -> tuple[dict[str, Any], list[str]]:
    if profile is None:
        return (
            {"status": CANNOT_ASSESS, "note": "No saved profile found to compare skills."},
            ["Complete your profile skills to assess skill fit."],
        )

    profile_terms = [
        str(item).strip()
        for item in [*(profile.skills or []), *(profile.services or []), *(profile.tools or [])]
        if str(item).strip()
    ]
    if not profile_terms:
        return (
            {"status": CANNOT_ASSESS, "note": "Your profile has no skills, services, or tools listed."},
            ["Add skills or services to your profile to assess skill fit."],
        )

    needed_texts = _collect_resolved_texts(
        points,
        answered_questions,
        categories=(PointCategory.DELIVERABLE, PointCategory.FEATURE, PointCategory.CONTEXT),
        checklist_keys=("deliverable", "features", "scope"),
    )
    if not needed_texts and project.project_type == ProjectType.OTHER:
        return (
            {"status": CANNOT_ASSESS, "note": "No confirmed deliverables or scope to compare skills against."},
            ["Confirm project deliverables before assessing skill fit."],
        )

    combined_needs = " ".join(needed_texts)
    type_label = ProjectType(project.project_type).label if project.project_type in ProjectType.values else ""

    matched_terms: list[str] = []
    for term in profile_terms:
        if _whole_word_match(term, combined_needs) or (type_label and _whole_word_match(term, type_label)):
            matched_terms.append(term)

    if matched_terms:
        unique_matches = list(dict.fromkeys(matched_terms))
        return (
            {"status": "match", "note": f"Matches {', '.join(unique_matches)}."},
            [],
        )

    # Failed text match is not proof of a missing skill (e.g. "A4 flyer" vs "graphic design").
    # Report "gap" only when clearly supported (non-other project type with no matching domain/skills).
    if project.project_type != ProjectType.OTHER and needed_texts:
        return (
            {
                "status": "gap",
                "note": f"No profile skills match {type_label} or confirmed deliverables.",
            },
            [f"Skill gap: your profile does not list {type_label} or the requested deliverables."],
        )

    return (
        {
            "status": CANNOT_ASSESS,
            "note": "Could not confirm a direct skill match from the current project details.",
        },
        ["Review confirmed deliverables against your profile skills."],
    )


def _parse_budget_amount(texts: list[str], default_currency: str) -> tuple[Decimal | None, str | None]:
    for text in texts:
        if RANGE_PATTERN.search(text):
            return None, None
        detected_currency: str | None = None
        for pat, curr in CURRENCY_PATTERNS:
            if re.search(pat, text, re.IGNORECASE):
                detected_currency = curr
                break

        def _apply_multiplier(num_str: str, suffix: str | None) -> Decimal | None:
            try:
                val = Decimal(num_str.replace(",", ""))
            except InvalidOperation:
                return None
            suf = (suffix or "").lower()
            if suf == "k":
                val *= Decimal("1000")
            elif suf in ("lakh", "lakhs", "lac", "lacs"):
                val *= Decimal("100000")
            return val

        if detected_currency is not None:
            match = re.search(
                r"(?:₹|rs\.?|inr|usd|\$|eur|€|gbp|£)\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\b",
                text,
                re.IGNORECASE,
            )
            if not match:
                match = re.search(
                    r"([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\s*(?:inr|rs\.?|usd|eur|gbp)",
                    text,
                    re.IGNORECASE,
                )
            if match:
                val = _apply_multiplier(match.group(1), match.group(2))
                return (val, detected_currency) if val is not None else (None, None)
        else:
            plain_match = re.fullmatch(r"\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\s*", text, re.IGNORECASE)
            if plain_match:
                val = _apply_multiplier(plain_match.group(1), plain_match.group(2))
                return (val, default_currency) if val is not None else (None, None)
    return None, None


def _assess_budget(
    profile: Profile | None,
    points: list[Point],
    answered_questions: list[Question],
    estimated_hours: float | None,
) -> tuple[dict[str, Any], list[str]]:
    currency = profile.currency if profile and profile.currency else "INR"
    budget_texts = _collect_resolved_texts(
        points,
        answered_questions,
        categories=(PointCategory.BUDGET,),
        checklist_keys=("budget",),
    )
    client_budget, budget_currency = _parse_budget_amount(budget_texts, currency)

    expected_min: Decimal | None = None
    if profile is not None:
        candidates: list[Decimal] = []
        if profile.hourly_rate is not None and estimated_hours is not None:
            candidates.append(profile.hourly_rate * Decimal(str(estimated_hours)))
        if profile.min_project_price is not None:
            candidates.append(profile.min_project_price)
        if candidates:
            expected_min = max(candidates)

    if client_budget is None or expected_min is None:
        risks = []
        if client_budget is None:
            risks.append("Client budget is missing or unclear.")
        if expected_min is None:
            risks.append("Your profile rate or estimated hours are missing to check budget.")
        return (
            {
                "status": CANNOT_ASSESS,
                "client_budget": float(client_budget) if client_budget is not None else None,
                "expected_min": float(expected_min) if expected_min is not None else None,
                "difference": None,
                "currency": budget_currency or currency,
            },
            risks,
        )

    if budget_currency and budget_currency != currency:
        return (
            {
                "status": CANNOT_ASSESS,
                "client_budget": float(client_budget),
                "expected_min": float(expected_min),
                "difference": None,
                "currency": budget_currency,
            },
            [f"Client budget currency ({budget_currency}) differs from profile currency ({currency})."],
        )

    diff = client_budget - expected_min
    if diff < 0:
        return (
            {
                "status": "underpriced",
                "client_budget": float(client_budget),
                "expected_min": float(expected_min),
                "difference": float(diff),
                "currency": currency,
            },
            [f"Client budget is {abs(diff):,.0f} {currency} below your expected minimum ({expected_min:,.0f} {currency})."],
        )

    return (
        {
            "status": "ok",
            "client_budget": float(client_budget),
            "expected_min": float(expected_min),
            "difference": float(diff),
            "currency": currency,
        },
        [],
    )


def _parse_due_date(texts: list[str], today: datetime.date) -> datetime.date | None:
    weekdays = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6,
    }
    for text in texts:
        iso_match = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text)
        if iso_match:
            try:
                return datetime.date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3)))
            except ValueError:
                pass

        dmy_match = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b", text)
        if dmy_match:
            try:
                return datetime.date(int(dmy_match.group(3)), int(dmy_match.group(2)), int(dmy_match.group(1)))
            except ValueError:
                pass

        rel_days_match = re.search(r"\bin\s+(\d+)\s+days?\b", text, re.IGNORECASE)
        if rel_days_match:
            return today + datetime.timedelta(days=int(rel_days_match.group(1)))

        next_wd_match = re.search(
            r"\bnext\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
            text,
            re.IGNORECASE,
        )
        if next_wd_match:
            target_wd = weekdays[next_wd_match.group(1).lower()]
            days_ahead = (target_wd - today.weekday()) % 7
            if days_ahead == 0:
                days_ahead = 7
            return today + datetime.timedelta(days=days_ahead)

        dm_match = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)(?:\s+(\d{4}))?\b", text, re.IGNORECASE)
        if dm_match:
            day = int(dm_match.group(1))
            month = MONTH_MAP.get(dm_match.group(2).lower())
            year = int(dm_match.group(3)) if dm_match.group(3) else None
            if month:
                try:
                    if year is not None:
                        return datetime.date(year, month, day)
                    candidate = datetime.date(today.year, month, day)
                    if candidate < today:
                        candidate = datetime.date(today.year + 1, month, day)
                    return candidate
                except ValueError:
                    pass

        md_match = re.search(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b", text, re.IGNORECASE)
        if md_match:
            month = MONTH_MAP.get(md_match.group(1).lower())
            day = int(md_match.group(2))
            year = int(md_match.group(3)) if md_match.group(3) else None
            if month:
                try:
                    if year is not None:
                        return datetime.date(year, month, day)
                    candidate = datetime.date(today.year, month, day)
                    if candidate < today:
                        candidate = datetime.date(today.year + 1, month, day)
                    return candidate
                except ValueError:
                    pass
    return None


def _count_booked_days(booked_dates: list[dict[str, Any]], start: datetime.date, end: datetime.date) -> int:
    booked = 0
    for entry in booked_dates or []:
        if not isinstance(entry, dict):
            continue
        try:
            b_start = datetime.date.fromisoformat(str(entry.get("start", "")))
            b_end = datetime.date.fromisoformat(str(entry.get("end", "")))
        except ValueError:
            continue
        overlap_start = max(start, b_start)
        overlap_end = min(end, b_end)
        if overlap_start <= overlap_end:
            booked += (overlap_end - overlap_start).days + 1
    return booked


def _assess_deadline(
    profile: Profile | None,
    points: list[Point],
    answered_questions: list[Question],
    estimated_hours: float | None,
    today: datetime.date,
) -> tuple[dict[str, Any], list[str]]:
    deadline_texts = _collect_resolved_texts(
        points,
        answered_questions,
        categories=(PointCategory.DEADLINE,),
        checklist_keys=("deadline",),
    )
    due_date = _parse_due_date(deadline_texts, today)
    if due_date is None:
        return (
            {"status": CANNOT_ASSESS, "due_date": None, "available_hours": None},
            ["Project deadline is missing or too vague to assess."],
        )

    if due_date < today:
        return (
            {"status": "not_achievable", "due_date": due_date.isoformat(), "available_hours": 0},
            [f"Deadline ({due_date.isoformat()}) is already in the past."],
        )

    if profile is None or profile.weekly_available_hours is None:
        return (
            {"status": CANNOT_ASSESS, "due_date": due_date.isoformat(), "available_hours": None},
            ["Weekly available hours are missing from your profile."],
        )

    total_days = (due_date - today).days + 1
    booked_days = _count_booked_days(profile.booked_dates or [], today, due_date)
    free_days = max(0, total_days - booked_days)
    available_hours = round((profile.weekly_available_hours / 7.0) * free_days)

    if estimated_hours is not None:
        if available_hours < estimated_hours:
            return (
                {"status": "not_achievable", "due_date": due_date.isoformat(), "available_hours": available_hours},
                [f"Only {available_hours} hrs available before {due_date.isoformat()} for {estimated_hours} hrs of work."],
            )
        if available_hours < estimated_hours * 1.25:
            return (
                {"status": "tight", "due_date": due_date.isoformat(), "available_hours": available_hours},
                [f"Timeline is tight: {available_hours} hrs available for {estimated_hours} hrs of work."],
            )

    if available_hours <= 0:
        return (
            {"status": "not_achievable", "due_date": due_date.isoformat(), "available_hours": 0},
            [f"No available hours before {due_date.isoformat()}."],
        )

    return (
        {"status": "achievable", "due_date": due_date.isoformat(), "available_hours": available_hours},
        [],
    )


def compute_project_fit(
    *,
    project: Project,
    profile: Profile | None,
    estimated_hours: float | None = None,
    today: datetime.date | None = None,
) -> dict[str, Any]:
    """Compute a deterministic fit report for a project against the user's profile."""
    ref_today = today or timezone.localdate()
    points = list(project.points.all())
    answered_questions = list(
        project.questions.filter(status=QuestionStatus.ANSWERED).exclude(answer="")
    )

    completeness_score = (
        project.completeness_score
        if project.completeness_score is not None
        else calculate_completeness_score(points, project.project_type)
    )

    skills_res, skills_risks = _assess_skills(project, profile, points, answered_questions)
    budget_res, budget_risks = _assess_budget(profile, points, answered_questions, estimated_hours)
    deadline_res, deadline_risks = _assess_deadline(profile, points, answered_questions, estimated_hours, ref_today)

    risks = [*skills_risks, *budget_risks, *deadline_risks]

    if skills_res["status"] == "gap" or deadline_res["status"] == "not_achievable":
        suggestion = "consider_declining"
    elif (
        skills_res["status"] == "match"
        and budget_res["status"] == "ok"
        and deadline_res["status"] == "achievable"
    ):
        suggestion = "accept"
    else:
        suggestion = "ask_first"

    return {
        "completeness_score": completeness_score,
        "skills": skills_res,
        "budget": budget_res,
        "deadline": deadline_res,
        "risks": risks,
        "suggestion": suggestion,
    }
