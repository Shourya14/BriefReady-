"""Brief-version update helpers for approved changes (Owner: Shridhar)."""

from copy import deepcopy
from decimal import Decimal

from core.models import Change, ChangeType


class ChangeApprovalError(Exception):
    """Raised when a change cannot be approved safely without user action."""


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
