"""Evidence ledger and candidate-vs-requirement heatmap builders."""

from __future__ import annotations

from typing import Any

from sharingan.models import CandidateResult, JobDescription


def build_heatmap_matrix(
    candidates: list[CandidateResult],
    jd: JobDescription,
) -> dict[str, Any]:
    """Build the candidate-versus-requirement matrix for the Requirement Heatmap screen."""
    skill_reqs = [r for r in jd.requirements if r.category in ("required", "preferred")]
    ranked = [c for c in candidates if c.rank is not None]

    rows = []
    shown_or_listed_counts = {r.req_id: 0 for r in skill_reqs}

    for cand in ranked:
        ev_by_req = {e.req_id: e for e in cand.evidence}
        cells = []
        for req in skill_reqs:
            ev = ev_by_req.get(req.req_id)
            status = ev.status if ev else "not_found"
            if status in ("demonstrated", "listed", "unreliable"):
                shown_or_listed_counts[req.req_id] += 1
            cells.append(
                {
                    "req_id": req.req_id,
                    "requirement": req.text,
                    "category": req.category,
                    "status": status,
                    "evidence": ev.evidence if ev else "No supporting evidence found.",
                    "section": ev.section if ev else "none",
                    "source": ev.source if ev else cand.filename,
                    "earned_points": ev.earned_points if ev else 0.0,
                    "max_points": ev.max_points if ev else 0.0,
                }
            )
        rows.append(
            {
                "candidate_id": cand.candidate_id,
                "rank": cand.rank,
                "total": cand.score.total,
                "needs_review": cand.needs_review,
                "cells": cells,
            }
        )

    columns = [
        {
            "req_id": r.req_id,
            "label": r.text,
            "category": r.category,
            "shown_or_listed": f"{shown_or_listed_counts[r.req_id]}/{len(ranked)}" if ranked else "0/0",
        }
        for r in skill_reqs
    ]

    return {"columns": columns, "rows": rows}
