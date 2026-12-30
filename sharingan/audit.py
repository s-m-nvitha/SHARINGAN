"""Extraction audit and reproducibility metadata."""

from __future__ import annotations

from typing import Any

from sharingan.models import CandidateResult


def build_audit_report(candidates: list[CandidateResult]) -> dict[str, Any]:
    """Summarize parsing outcomes, warnings, and human-review items."""
    needs_review_items = []
    parsed_cleanly = []

    for c in candidates:
        if c.needs_review or c.extraction_status != "success":
            needs_review_items.append(
                {
                    "candidate_id": c.candidate_id,
                    "filename": c.filename,
                    "status": c.extraction_status,
                    "rank": c.rank,
                    "score": c.score.total if c.rank is not None else None,
                    "char_count": c.char_count,
                    "stopped_at": c.stopped_at,
                    "error": c.error,
                    "warnings": c.warnings,
                    "reviewed": c.reviewed,
                    "review_reasons": c.review_reasons,
                }
            )
        else:
            parsed_cleanly.append(c.filename)

    return {
        "total_files": len(candidates),
        "parsed_cleanly_count": len(parsed_cleanly),
        "needs_review_count": len(needs_review_items),
        "failed_count": sum(1 for c in candidates if c.extraction_status == "failed"),
        "ranked_count": sum(1 for c in candidates if c.rank is not None),
        "needs_review_items": needs_review_items,
        "parsed_cleanly_files": parsed_cleanly,
    }
