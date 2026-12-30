"""Deterministic candidate ranking with explicit tie-breaking and unparsed handling."""

from __future__ import annotations

from sharingan.models import CandidateResult


def rank_candidates(candidates: list[CandidateResult]) -> list[CandidateResult]:
    """Rank successfully parsed candidates deterministically; keep failed parses unranked."""
    rankable = [c for c in candidates if c.extraction_status != "failed"]
    unrankable = [c for c in candidates if c.extraction_status == "failed"]

    rankable.sort(
        key=lambda c: (
            -c.score.total,
            -c.score.required_skills,
            -c.score.semantic_relevance,
            c.candidate_id,
        )
    )

    for idx, cand in enumerate(rankable, start=1):
        cand.rank = idx
        cand.pipeline_steps["rank"] = "done"

    for cand in unrankable:
        cand.rank = None
        cand.pipeline_steps["rank"] = "pending"

    return rankable + unrankable
