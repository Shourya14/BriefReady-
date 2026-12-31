"""Change detection placeholder and brief-version update helpers (Owner: Shridhar).

NOTE: `compare_message_with_agreed_brief_placeholder` is a deterministic
PLACEHOLDER until Om's AI comparison in `backend/ai/` is connected.
"""

from copy import deepcopy
from decimal import Decimal
import re

from core.models import Brief, Change, ChangeType


class ChangeApprovalError(Exception):
    """Raised when a change cannot be approved safely without user action."""


def _verify_quote_in_text(quote: str, source_text: str) -> str:
    """Ensure the returned quote is an exact substring of `source_text`."""
    cleaned = quote.strip()
    if cleaned and cleaned in source_text:
        return cleaned
    return source_text.strip()


def compare_message_with_agreed_brief_placeholder(
    raw_text: str,
    agreed_brief: Brief,
) -> list[dict]:
    """PLACEHOLDER for Om's AI comparison (`backend/ai/`).

    Compares `raw_text` against `agreed_brief` using simple keyword rules and
    returns changes labeled `added`, `changed`, `removed`, or `conflict`, each
    with an exact quote from `raw_text`.
    """
    text = raw_text.strip()
    if not text:
        return []

    clauses = [c.strip() for c in re.split(r"(?<=[.!?])\s+|\n+", text) if c.strip()]
    if not clauses:
        clauses = [text]

    results = []
    for clause in clauses:
        lower = clause.lower()
        if any(kw in lower for kw in ("conflict", "impossible", "by tomorrow", "urgent")):
            change_type = ChangeType.CONFLICT
        elif any(kw in lower for kw in ("remove", "drop", "cancel", "no longer need", "skip", "without")):
            change_type = ChangeType.REMOVED
        elif any(kw in lower for kw in ("change", "replace", "switch", "update", "instead", "move deadline")):
            change_type = ChangeType.CHANGED
        else:
            change_type = ChangeType.ADDED

        quote = _verify_quote_in_text(clause, raw_text)
        results.append(
            {
                "change_type": change_type,
                "summary": f"[Placeholder - not AI] {clause}",
                "quote": quote,
            }
        )
    return results


def _find_matching_indices(items: list, change: Change) -> list[tuple[int, str]]:
    """Find items in a brief list that plausibly match the change quote/summary."""
    matches = []
    quote_lower = (change.quote or "").strip().lower()
    summary_lower = (change.summary or "").strip().lower()
    for idx, item in enumerate(items):
        if not isinstance(item, str):
            continue
        item_lower = item.strip().lower()
        if not item_lower:
            continue
        if item_lower in quote_lower or item_lower in summary_lower:
            matches.append((idx, item))
    return matches


def apply_approved_change_to_content(
    latest_content: dict,
    change: Change,
    updated_content: dict | None = None,
) -> dict:
    """Build the next brief version's content from the latest agreed brief."""
    if change.change_type == ChangeType.CONFLICT:
        raise ChangeApprovalError(
            "A conflict must be resolved before approval. "
            "Edit or relabel this change once resolved with the client."
        )

    if updated_content is not None:
        new_content = deepcopy(updated_content)
    else:
        new_content = deepcopy(latest_content or {})
        deliverables = list(new_content.get("deliverables") or [])
        features = list(new_content.get("features") or [])

        if change.change_type == ChangeType.ADDED:
            deliverables.append(change.summary)
            new_content["deliverables"] = deliverables
        elif change.change_type in (ChangeType.REMOVED, ChangeType.CHANGED):
            d_matches = _find_matching_indices(deliverables, change)
            f_matches = _find_matching_indices(features, change)
            total_matches = len(d_matches) + len(f_matches)

            if total_matches != 1:
                raise ChangeApprovalError(
                    "Cannot safely determine which brief item is affected by this "
                    f"'{change.change_type}' change. Please pass 'updated_content' "
                    "with the edited brief content before approving."
                )

            if d_matches:
                idx, old_item = d_matches[0]
                if change.change_type == ChangeType.REMOVED:
                    deliverables.pop(idx)
                    removed_list = list(new_content.get("removed_items") or [])
                    removed_list.append(old_item)
                    new_content["removed_items"] = removed_list
                else:
                    deliverables[idx] = change.summary
                new_content["deliverables"] = deliverables
            else:
                idx, old_item = f_matches[0]
                if change.change_type == ChangeType.REMOVED:
                    features.pop(idx)
                    removed_list = list(new_content.get("removed_items") or [])
                    removed_list.append(old_item)
                    new_content["removed_items"] = removed_list
                else:
                    features[idx] = change.summary
                new_content["features"] = features

    approved_changes = list(new_content.get("approved_changes") or [])
    approved_changes.append(
        {
            "change_id": str(change.id),
            "change_type": change.change_type,
            "summary": change.summary,
            "quote": change.quote,
            "estimated_hours": str(change.estimated_hours) if change.estimated_hours is not None else None,
            "estimated_charge": str(change.estimated_charge) if change.estimated_charge is not None else None,
        }
    )
    new_content["approved_changes"] = approved_changes

    prev_hours = Decimal(str(new_content.get("extra_hours") or "0"))
    prev_charge = Decimal(str(new_content.get("extra_charge") or "0"))
    if change.estimated_hours is not None:
        prev_hours += change.estimated_hours
    if change.estimated_charge is not None:
        prev_charge += change.estimated_charge
    new_content["extra_hours"] = str(prev_hours)
    new_content["extra_charge"] = str(prev_charge)

    return new_content
