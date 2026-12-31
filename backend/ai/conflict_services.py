"""Deterministic conflict and deadline-risk detection for request analysis (Owner: Om)."""

from __future__ import annotations

import datetime
import re

from django.utils import timezone

from .date_utils import _parse_due_date

NUMBER_WORDS: dict[str, int] = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
}

_NUM_PATTERN = (
    r"\d+|a\s+couple(?:\s+of)?|"
    + "|".join(k for k in NUMBER_WORDS if k not in {"a", "an"})
    + r"|an?"
)

_DEADLINE_PREFIX_RE = re.compile(
    rf"\b(?P<cue>in|within|by|under|before|until|"
    rf"deadline(?:\s+(?:is|of))?|due(?:\s+(?:in|by|within))?|"
    rf"ready\s+in|deliver(?:ed|y)?\s+(?:in|within|by)|"
    rf"need\s+(?:it|this)\s+(?:in|within|by)|"
    rf"turnaround(?:\s+(?:of|is))?)\s+"
    rf"(?P<num>{_NUM_PATTERN})\s+"
    rf"(?P<unit>hours?|hrs?|days?|weeks?|wks?)\b"
    rf"(?:\s+(?P<after>(?:of|for)\s+)?(?P<post>support|maintenance|warranty|revisions?|guarantee))?",
    re.IGNORECASE,
)

_DEADLINE_SUFFIX_RE = re.compile(
    rf"\b(?P<num>{_NUM_PATTERN})[-\s]+(?P<unit>hours?|hrs?|days?|weeks?|wks?)\s+"
    rf"(?P<cue>deadline|turnaround|delivery|timeframe|timeline)\b",
    re.IGNORECASE,
)

_IMMEDIATE_DEADLINE_RE = re.compile(
    r"\b(?:need\s+(?:it|this)|deliver(?:y|ed)?|ready|due|finish(?:ed)?|complete(?:d)?|"
    r"deadline(?:\s+is)?)\s+(?:by\s+)?"
    r"(?P<imm>today|tonight|tomorrow|asap|eod|end\s+of\s+day)\b",
    re.IGNORECASE,
)

_DATE_CLAUSE_RE = re.compile(
    r"\b(?:by|before|due(?:\s+on)?|deadline(?:\s+(?:is|of))?|until)\s+"
    r"(?P<date_part>[^,.;!\n]+)",
    re.IGNORECASE,
)

_NEGATION_RE = re.compile(
    r"\b(?:no|not|without|never|none|zero|skip|exclude|excluding|except|"
    r"don't\s+need|do\s+not\s+need|doesn't\s+need|does\s+not\s+need|"
    r"won't\s+need|will\s+not\s+need|no\s+need\s+for|"
    r"not\s+looking\s+for|don't\s+want|do\s+not\s+want)\b",
    re.IGNORECASE,
)

COMPLEX_SCOPE_TERMS: tuple[str, ...] = (
    "online store",
    "e-commerce",
    "ecommerce",
    "webshop",
    "shopping cart",
    "payment gateway",
    "checkout",
    "full website",
    "complete website",
    "web app",
    "mobile app",
    "ios app",
    "android app",
    "saas",
    "marketplace",
    "crm",
    "erp",
    "dashboard",
    "full brand identity",
    "complete rebrand",
    "pcb",
    "firmware",
)

STATIC_SITE_TERMS: tuple[str, ...] = (
    "static website",
    "static site",
    "no backend",
)

DYNAMIC_FEATURE_TERMS: tuple[str, ...] = (
    "user login",
    "login",
    "authentication",
    "database",
    "payment gateway",
    "payments",
    "payment",
    "checkout",
    "admin panel",
)

SINGLE_PAGE_TERMS: tuple[str, ...] = (
    "one-page",
    "one page",
    "single-page",
    "single page",
)

MULTI_PAGE_TERMS: tuple[str, ...] = (
    "multi-page",
    "multi page",
    "multiple pages",
)


def _parse_number(token: str) -> float | None:
    cleaned = " ".join(token.lower().split())
    if cleaned.startswith("a couple"):
        return 2.0
    if cleaned in NUMBER_WORDS:
        return float(NUMBER_WORDS[cleaned])
    try:
        return float(cleaned)
    except ValueError:
        return None


def _unit_to_days(value: float, unit: str) -> float:
    u = unit.lower()
    if u.startswith(("hour", "hr")):
        return value / 24.0
    if u.startswith(("week", "wk")):
        return value * 7.0
    return value


def _is_negated_at(text: str, match_start: int) -> bool:
    """Return True if a negation cue precedes match_start within the same clause."""
    window_start = max(0, match_start - 45)
    prefix = text[window_start:match_start]
    # Limit negation check to the current clause (after last punctuation).
    last_sep = max(
        prefix.rfind(","),
        prefix.rfind("."),
        prefix.rfind(";"),
        prefix.rfind("!"),
        prefix.rfind("?"),
        prefix.rfind("\n"),
    )
    if last_sep != -1:
        prefix = prefix[last_sep + 1 :]
    return _NEGATION_RE.search(prefix) is not None


def _find_affirmed_term(text: str, terms: tuple[str, ...]) -> str | None:
    """Return the first non-negated whole-word/phrase match from terms."""
    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            if not _is_negated_at(text, match.start()):
                return match.group(0)
    return None


def _extract_deadlines(raw_text: str, today: datetime.date) -> list[tuple[float, str]]:
    """Extract explicit deadline durations (in days) and labels from raw_text."""
    found: list[tuple[float, str]] = []
    seen_spans: list[tuple[int, int]] = []

    def _overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in seen_spans)

    for match in _DEADLINE_PREFIX_RE.finditer(raw_text):
        if match.group("post"):
            continue
        num = _parse_number(match.group("num"))
        if num is None or num <= 0:
            continue
        days = _unit_to_days(num, match.group("unit"))
        label = f"{match.group('num')} {match.group('unit')}"
        found.append((days, label))
        seen_spans.append(match.span())

    for match in _DEADLINE_SUFFIX_RE.finditer(raw_text):
        if _overlaps(*match.span()):
            continue
        num = _parse_number(match.group("num"))
        if num is None or num <= 0:
            continue
        days = _unit_to_days(num, match.group("unit"))
        label = f"{match.group('num')} {match.group('unit')}"
        found.append((days, label))
        seen_spans.append(match.span())

    for match in _IMMEDIATE_DEADLINE_RE.finditer(raw_text):
        if _overlaps(*match.span()):
            continue
        found.append((1.0, match.group("imm")))
        seen_spans.append(match.span())

    for match in _DATE_CLAUSE_RE.finditer(raw_text):
        if _overlaps(*match.span()):
            continue
        date_part = match.group("date_part").strip()
        due_date = _parse_due_date([date_part], today)
        if due_date is not None:
            delta_days = (due_date - today).days
            if delta_days >= 0:
                found.append((float(delta_days), due_date.isoformat()))
                seen_spans.append(match.span())

    return found


def detect_request_conflicts(
    raw_text: str,
    project_type: str = "",
    today: datetime.date | None = None,
) -> list[str]:
    """Detect deadline-risk and scope-contradiction warnings from raw_text."""
    norm_text = " ".join((raw_text or "").split())
    if not norm_text:
        return []

    ref_today = today if today is not None else timezone.localdate()
    conflicts: list[str] = []

    deadlines = _extract_deadlines(norm_text, ref_today)
    complex_scope = _find_affirmed_term(norm_text, COMPLEX_SCOPE_TERMS)

    if deadlines:
        min_days, min_label = min(deadlines, key=lambda item: item[0])
        if complex_scope is not None and min_days <= 7.0:
            conflicts.append(
                f"Deadline risk: '{complex_scope}' is a large scope for a {min_label} deadline."
            )
        elif min_days <= 1.0:
            conflicts.append(
                f"Deadline risk: '{min_label}' leaves very little turnaround time."
            )

        distinct_days: list[tuple[float, str]] = []
        for days, label in deadlines:
            if not any(abs(days - existing_days) < 0.5 for existing_days, _ in distinct_days):
                distinct_days.append((days, label))
        if len(distinct_days) >= 2:
            conflicts.append(
                f"Conflicting deadlines mentioned in the request "
                f"({distinct_days[0][1]} vs {distinct_days[1][1]})."
            )

    static_term = _find_affirmed_term(norm_text, STATIC_SITE_TERMS)
    dynamic_term = _find_affirmed_term(norm_text, DYNAMIC_FEATURE_TERMS)
    if static_term is not None and dynamic_term is not None:
        conflicts.append(
            f"Scope conflict: '{static_term}' requirement conflicts with dynamic feature '{dynamic_term}'."
        )

    single_page = _find_affirmed_term(norm_text, SINGLE_PAGE_TERMS)
    multi_page = _find_affirmed_term(norm_text, MULTI_PAGE_TERMS)
    if single_page is not None and multi_page is not None:
        conflicts.append(
            "Scope conflict: single-page requirement conflicts with multi-page scope."
        )

    return list(dict.fromkeys(conflicts))
