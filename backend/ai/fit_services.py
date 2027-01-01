"""Deterministic project fit report calculation (Owner: Om)."""

from __future__ import annotations

import datetime
import json
import logging
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings
from django.utils import timezone
from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from core.models import (
    Point,
    PointCategory,
    PointLabel,
    Profile,
    Project,
    ProjectType,
    Question,
    QuestionStatus,
    Source,
)

from .services import calculate_completeness_score

logger = logging.getLogger(__name__)

CANNOT_ASSESS = "cannot_assess"


class FitAnalysisUnavailableError(Exception):
    """Raised when Gemini skill analysis fails or is unavailable."""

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


def _extract_profile_skills(profile: Profile | None) -> list[str]:
    if profile is None:
        return []
    raw_items: list[str] = []
    for item in [*(profile.skills or []), *(profile.services or []), *(profile.tools or [])]:
        if isinstance(item, str) and item.strip():
            raw_items.append(item.strip())
    for entry in profile.skill_items or []:
        if isinstance(entry, dict):
            name = str(entry.get("name", "")).strip()
            if name:
                raw_items.append(name)
        elif isinstance(entry, str) and entry.strip():
            raw_items.append(entry.strip())
    # Deduplicate case-insensitively while preserving original casing
    seen: set[str] = set()
    unique: list[str] = []
    for s in raw_items:
        low = s.lower()
        if low not in seen:
            seen.add(low)
            unique.append(s)
    return unique


def _call_gemini_skill_match(
    profile_skills: list[str],
    project_type: str,
    client_texts: list[str],
) -> tuple[list[dict[str, str]], list[str]]:
    api_key = getattr(settings, "GEMINI_API_KEY", "").strip()
    if not api_key:
        raise FitAnalysisUnavailableError("Analysis is unavailable, try again.")

    model_name = getattr(settings, "GEMINI_MODEL", "gemini-3-flash-preview").strip() or "gemini-3-flash-preview"
    prompt = (
        "You are matching a freelancer's saved skills against a client's project request by MEANING, not exact words.\n"
        "For example, 'design a gear' matches 'AutoCAD' or '3D CAD'.\n"
        "Rules:\n"
        "1. Identify what technical/creative skills or deliverables the project needs.\n"
        "2. Match each need ONLY against the freelancer's SAVED SKILLS list below. Never invent skills not in SAVED SKILLS.\n"
        "3. Return ONLY valid JSON with this exact shape:\n"
        '{"matched_skills": [{"skill": "<exact name from SAVED SKILLS>", "match_type": "direct"|"partial", "reason": "<short reason>"}], '
        '"missing_needs": ["<need not covered by saved skills>"]}\n\n'
        f"Project type: {project_type}\n"
        f"SAVED SKILLS: {json.dumps(profile_skills)}\n\n"
        "<client_messages>\n"
        + "\n---\n".join(client_texts)[:6000]
        + "\n</client_messages>"
    )

    client = genai.Client(
        api_key=api_key,
        http_options=genai_types.HttpOptions(api_version="v1beta", timeout=15000),
    )
    candidates = list(dict.fromkeys([model_name, "gemini-3-flash-preview", "gemini-flash-lite-latest"]))
    resp = None
    last_exc: Exception | None = None
    for cand in candidates:
        try:
            resp = client.models.generate_content(
                model=cand,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            last_exc = None
            break
        except (genai_errors.APIError, TimeoutError, OSError) as exc:
            last_exc = exc
            logger.warning("Gemini skill match failed for %s: %s", cand, exc)
        except Exception as exc:
            last_exc = exc
            logger.warning("Unexpected Gemini skill match error for %s: %s", cand, exc)

    if resp is None:
        detail = str(last_exc)[:120] if last_exc else "timeout"
        raise FitAnalysisUnavailableError(f"Analysis is unavailable, try again ({type(last_exc).__name__ if last_exc else 'timeout'}: {detail}).") from last_exc

    raw = (getattr(resp, "text", None) or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    try:
        data = json.loads(raw)
    except Exception as exc:
        raise FitAnalysisUnavailableError("Analysis is unavailable, try again.") from exc

    allowed_by_lower = {s.lower(): s for s in profile_skills}
    matched: list[dict[str, str]] = []
    seen_skills: set[str] = set()
    for item in data.get("matched_skills") or []:
        if not isinstance(item, dict):
            continue
        raw_skill = str(item.get("skill", "")).strip()
        canonical = allowed_by_lower.get(raw_skill.lower())
        if not canonical or canonical.lower() in seen_skills:
            continue
        seen_skills.add(canonical.lower())
        m_type = str(item.get("match_type", "direct")).lower()
        if m_type not in ("direct", "partial"):
            m_type = "direct"
        matched.append({
            "skill": canonical,
            "match_type": m_type,
            "reason": str(item.get("reason", "")).strip() or "Matches project requirements.",
        })

    missing = [
        str(n).strip()
        for n in (data.get("missing_needs") or [])
        if isinstance(n, str) and n.strip()
    ]
    return matched, missing


def _assess_skills(
    project: Project,
    profile: Profile | None,
    points: list[Point],
    answered_questions: list[Question],
    sources: list[Source],
) -> tuple[dict[str, Any], list[str]]:
    if profile is None:
        return (
            {"status": CANNOT_ASSESS, "note": "No saved profile found. Add your skills in Profile.", "matched_skills": [], "missing_needs": []},
            ["Add skills to your profile to assess skill fit."],
        )

    profile_terms = _extract_profile_skills(profile)
    if not profile_terms:
        return (
            {"status": CANNOT_ASSESS, "note": "Your profile has no skills saved yet. Add skills to your profile.", "matched_skills": [], "missing_needs": []},
            ["Add skills or services to your profile to assess skill fit."],
        )

    client_texts = [s.raw_text.strip() for s in sources if s.raw_text and s.raw_text.strip()]
    for pt in points:
        if pt.label != PointLabel.MISSING and pt.text.strip():
            client_texts.append(pt.text.strip())
    for q in answered_questions:
        if q.answer.strip():
            client_texts.append(q.answer.strip())

    if not client_texts:
        return (
            {"status": CANNOT_ASSESS, "note": "Send the client's request first to check skill fit.", "matched_skills": [], "missing_needs": []},
            ["Send the client's request first."],
        )

    try:
        matched, missing = _call_gemini_skill_match(profile_terms, project.project_type, client_texts)
        fallback_note = ""
    except FitAnalysisUnavailableError:
        combined = " ".join(client_texts).lower()
        matched = [
            {"skill": s, "match_type": "direct", "reason": "Keyword match (AI temporarily unavailable)."}
            for s in profile_terms
            if _whole_word_match(s, combined)
        ]
        missing = [] if matched else [project.project_type.replace("_", " ")]
        fallback_note = " (AI unavailable — retry for semantic match.)"

    if matched and not missing:
        names = ", ".join(m["skill"] for m in matched)
        return (
            {
                "status": "match",
                "note": f"Matches {names}.{fallback_note}",
                "matched_skills": matched,
                "missing_needs": [],
            },
            [],
        )
    if matched and missing:
        names = ", ".join(m["skill"] for m in matched)
        return (
            {
                "status": "partial",
                "note": f"Matches {names}; missing: {', '.join(missing)}.{fallback_note}",
                "matched_skills": matched,
                "missing_needs": missing,
            },
            [f"Missing skills for: {', '.join(missing)}."],
        )

    return (
        {
            "status": "gap",
            "note": f"No saved profile skills match the project needs ({', '.join(missing) or 'unspecified'}).{fallback_note}",
            "matched_skills": [],
            "missing_needs": missing,
        },
        [f"Skill gap: profile does not cover {', '.join(missing) or 'the requested deliverables'}."],
    )


def _parse_budget_amount(texts: list[str], default_currency: str) -> tuple[Decimal | None, str | None]:
    """Scan texts in order (newest first) and return the latest stated budget amount."""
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

    for text in texts:
        if not text or not text.strip():
            continue
        if RANGE_PATTERN.search(text):
            continue

        matches = list(re.finditer(
            r"(?:(₹|rs\.?|inr|usd|\$|eur|€|gbp|£)\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\b"
            r"|([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\s*(inr|rs\.?|usd|eur|gbp)\b)",
            text,
            re.IGNORECASE,
        ))
        if matches:
            last = matches[-1]
            if last.group(1):
                raw_curr, num_str, suf = last.group(1), last.group(2), last.group(3)
            else:
                num_str, suf, raw_curr = last.group(4), last.group(5), last.group(6)
            detected_currency = default_currency
            for pat, curr in CURRENCY_PATTERNS:
                if re.search(pat, raw_curr, re.IGNORECASE):
                    detected_currency = curr
                    break
            val = _apply_multiplier(num_str, suf)
            if val is not None:
                return val, detected_currency

        plain_match = re.fullmatch(r"\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?)?\s*", text, re.IGNORECASE)
        if plain_match:
            val = _apply_multiplier(plain_match.group(1), plain_match.group(2))
            if val is not None:
                return val, default_currency
    return None, None


def _assess_budget(
    profile: Profile | None,
    points: list[Point],
    answered_questions: list[Question],
    sources: list[Source],
    estimated_hours: float | None,
) -> tuple[dict[str, Any], list[str]]:
    currency = profile.currency if profile and profile.currency else "INR"
    budget_texts: list[str] = []
    for s in reversed(sources):
        if s.raw_text and s.raw_text.strip():
            budget_texts.append(s.raw_text.strip())
    for q in reversed(answered_questions):
        if q.answer.strip() and (q.category in (PointCategory.BUDGET, "price", "budget")):
            budget_texts.append(q.answer.strip())
    budget_texts.extend(
        _collect_resolved_texts(
            points,
            answered_questions,
            categories=(PointCategory.BUDGET,),
            checklist_keys=("budget",),
        )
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
    sources = list(project.sources.order_by("received_at"))
    answered_questions = list(
        project.questions.filter(status=QuestionStatus.ANSWERED).exclude(answer="").order_by("created_at")
    )

    completeness_score = (
        project.completeness_score
        if project.completeness_score is not None
        else calculate_completeness_score(points, project.project_type)
    )

    skills_res, skills_risks = _assess_skills(project, profile, points, answered_questions, sources)
    budget_res, budget_risks = _assess_budget(profile, points, answered_questions, sources, estimated_hours)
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
