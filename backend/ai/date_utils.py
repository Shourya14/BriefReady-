"""Shared date parsing helpers for AI services (Owner: Om)."""

from __future__ import annotations

import datetime
import re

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


def _parse_due_date(texts: list[str], today: datetime.date) -> datetime.date | None:
    for text in texts:
        iso_match = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text)
        if iso_match:
            try:
                return datetime.date(int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3)))
            except ValueError:
                pass

        dmy_match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", text)
        if dmy_match:
            try:
                return datetime.date(int(dmy_match.group(3)), int(dmy_match.group(2)), int(dmy_match.group(1)))
            except ValueError:
                pass

        dm_match = re.search(r"\b(\d{1,2})\s+([A-Za-z]+)(?:\s+(\d{4}))?\b", text)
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

        md_match = re.search(r"\b([A-Za-z]+)\s+(\d{1,2})(?:,?\s+(\d{4}))?\b", text)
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
