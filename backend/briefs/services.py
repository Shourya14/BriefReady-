"""Deterministic brief generation from saved points and answered questions (Owner: Om)."""

from __future__ import annotations

from typing import Iterable

from core.models import Point, PointCategory, PointLabel, Project, ProjectType, Question, QuestionStatus

from .schemas import BriefContent

TO_BE_CONFIRMED = "To be confirmed"

UNRESOLVED_ANSWERS = {
    "",
    "not sure",
    "i'm not sure",
    "im not sure",
    "unsure",
    "tbd",
    "tbc",
    "to be confirmed",
    "unknown",
    "don't know",
    "dont know",
    "not decided",
    "undecided",
    "maybe",
    "later",
    "n/a",
    "none",
}


def is_resolved_answer(answer: str | None) -> bool:
    clean = " ".join((answer or "").strip().lower().rstrip(".!?").split())
    return bool(clean) and clean not in UNRESOLVED_ANSWERS

GENERIC_WORKFLOW_STEPS: dict[str, list[str]] = {
    ProjectType.GRAPHIC_DESIGN: [
        "Clarify open points (proposal)",
        "Concept sketch (proposal)",
        "Client feedback (proposal)",
        "Final delivery (proposal)",
    ],
    ProjectType.SOFTWARE: [
        "Clarify open points (proposal)",
        "Technical setup & core build (proposal)",
        "Review & testing (proposal)",
        "Final delivery (proposal)",
    ],
    ProjectType.OTHER: [
        "Clarify open points (proposal)",
        "Initial draft (proposal)",
        "Client feedback (proposal)",
        "Final delivery (proposal)",
    ],
}


def _is_point_resolved(point: Point, answered_questions: list[Question]) -> bool:
    """Return True if the point is confirmed or resolved by an answered question."""
    if point.label == PointLabel.CONFIRMED:
        return True
    for q in answered_questions:
        if q.point_id == point.id and is_resolved_answer(q.answer):
            return True
        if q.category and (q.category == point.category or q.category == point.checklist_key) and is_resolved_answer(q.answer):
            return True
    return False


def _resolve_values(
    points: list[Point],
    answered_questions: list[Question],
    *,
    categories: tuple[str, ...] = (),
    checklist_keys: tuple[str, ...] = (),
) -> list[str]:
    """Build grounded values directly from answered questions and confirmed points.

    If an answered question covers a point or category/key, the client's answer wins.
    """
    point_by_id = {pt.id: pt for pt in points}
    answers: list[str] = []
    answered_point_ids = set()
    answered_keys = set()

    for q in answered_questions:
        ans = q.answer.strip()
        if not is_resolved_answer(ans):
            continue
        linked_pt = point_by_id.get(q.point_id) if q.point_id else None
        matches_q = q.category in categories or q.category in checklist_keys
        matches_pt = linked_pt is not None and (
            linked_pt.category in categories or linked_pt.checklist_key in checklist_keys
        )
        if matches_q or matches_pt:
            if ans not in answers:
                answers.append(ans)
            if linked_pt is not None:
                answered_point_ids.add(linked_pt.id)
            if q.category:
                answered_keys.add(q.category)

    values: list[str] = list(answers)
    for pt in points:
        if pt.label != PointLabel.CONFIRMED:
            continue
        if not (pt.category in categories or pt.checklist_key in checklist_keys):
            continue
        if pt.id in answered_point_ids or pt.category in answered_keys or pt.checklist_key in answered_keys:
            continue
        text = pt.text.strip()
        if text and text not in values:
            values.append(text)

    return values


def _build_done_tests(deliverables: list[str], features: list[str]) -> list[str]:
    """Build proposed 'done means' finish tests from confirmed/answered deliverables and features."""
    tests: list[str] = []
    for item in deliverables:
        tests.append(f"{item} delivered and approved by client (proposal)")
    for item in features:
        tests.append(f"{item} verified working as agreed (proposal)")
    if not tests:
        tests.append("Deliverables reviewed and approved by client (proposal)")
    return tests


def generate_brief_content(
    project: Project,
    points: Iterable[Point],
    answered_questions: Iterable[Question],
) -> BriefContent:
    """Build BriefContent deterministically from saved points and answered questions."""
    pts = list(points)
    answered = [q for q in answered_questions if q.status == QuestionStatus.ANSWERED and q.answer.strip()]

    goal_values = _resolve_values(
        pts,
        answered,
        categories=(PointCategory.DELIVERABLE, PointCategory.CONTEXT, PointCategory.OTHER),
        checklist_keys=("deliverable", "scope", "topic"),
    )
    goal = "; ".join(goal_values) if goal_values else TO_BE_CONFIRMED

    deliverables = _resolve_values(
        pts, answered, categories=(PointCategory.DELIVERABLE,), checklist_keys=("deliverable",)
    )
    features = _resolve_values(
        pts, answered, categories=(PointCategory.FEATURE,), checklist_keys=("features", "scope")
    )
    out_of_scope_vals = _resolve_values(
        pts, answered, categories=(PointCategory.CONSTRAINT,), checklist_keys=("out_of_scope", "constraints")
    )
    out_of_scope = out_of_scope_vals if out_of_scope_vals else [TO_BE_CONFIRMED]

    materials_vals = _resolve_values(
        pts,
        answered,
        categories=(PointCategory.RESPONSIBILITY,),
        checklist_keys=("materials", "content_owner", "assets", "references"),
    )
    materials = materials_vals if materials_vals else [TO_BE_CONFIRMED]

    deadline_vals = _resolve_values(pts, answered, categories=(PointCategory.DEADLINE,), checklist_keys=("deadline",))
    deadline = "; ".join(deadline_vals) if deadline_vals else TO_BE_CONFIRMED

    price_vals = _resolve_values(pts, answered, categories=(PointCategory.BUDGET,), checklist_keys=("budget",))
    price = "; ".join(price_vals) if price_vals else TO_BE_CONFIRMED

    revisions_vals = _resolve_values(pts, answered, categories=(), checklist_keys=("revisions",))
    revisions = "; ".join(revisions_vals) if revisions_vals else TO_BE_CONFIRMED

    open_points: list[str] = []
    seen_open: set[str] = set()
    for pt in pts:
        if not _is_point_resolved(pt, answered):
            label = pt.checklist_key or pt.category or pt.text
            if label and label.lower() not in seen_open:
                open_points.append(label)
                seen_open.add(label.lower())

    done_tests = _build_done_tests(deliverables, features)
    workflow_steps = list(
        GENERIC_WORKFLOW_STEPS.get(project.project_type, GENERIC_WORKFLOW_STEPS[ProjectType.OTHER])
    )

    return BriefContent(
        goal=goal,
        deliverables=deliverables,
        features=features,
        out_of_scope=out_of_scope,
        materials=materials,
        deadline=deadline,
        price=price,
        revisions=revisions,
        done_tests=done_tests,
        open_points=open_points,
        workflow_steps=workflow_steps,
    )
