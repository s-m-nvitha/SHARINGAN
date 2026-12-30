"""Deterministic, evidence-grounded explanations and pairwise candidate comparisons."""

from __future__ import annotations

from typing import Any

from sharingan.models import CandidateResult, JobDescription


def build_candidate_summary(cand: CandidateResult, jd: JobDescription) -> str:
    """Generate a concise, factual 1-line summary from actual evidence."""
    if cand.extraction_status == "failed":
        return f"Not scored: {cand.error or 'Document could not be parsed.'}"

    req_ev = [e for e in cand.evidence if e.category == "required"]
    dem = [e.requirement for e in req_ev if e.status == "demonstrated"]
    listed = [e.requirement for e in req_ev if e.status == "listed"]
    related = [e for e in req_ev if e.status == "related"]
    missing = [e.requirement for e in req_ev if e.status == "not_found"]

    parts: list[str] = []
    if dem:
        parts.append(f"Demonstrated {', '.join(dem[:3])}")
    if listed:
        parts.append(f"{', '.join(listed[:2])} listed only")
    if related:
        rel_desc = ", ".join(f"{e.matched_term or 'related'} (related to {e.requirement})" for e in related[:2])
        parts.append(rel_desc)
    if missing:
        parts.append(f"Missing {', '.join(missing[:2])}")
    if cand.extraction_status == "partial":
        parts.append("Layout warning: human review advised")

    return ". ".join(parts) + "." if parts else "No requirement evidence extracted."


def build_screening_trace(
    cand: CandidateResult,
    jd: JobDescription,
    total_ranked: int,
    passage_count: int,
) -> list[dict[str, str]]:
    """Build the 9-step inspectable Screening Trace shown on the Score Breakdown screen."""
    ev_counts = {
        "demonstrated": sum(1 for e in cand.evidence if e.status == "demonstrated"),
        "listed": sum(1 for e in cand.evidence if e.status == "listed"),
        "related": sum(1 for e in cand.evidence if e.status == "related"),
        "not_found": sum(1 for e in cand.evidence if e.status == "not_found"),
    }
    avg_sim = cand.score.details.get("avg_raw_cosine_similarity", 0.0)
    return [
        {"step": "1", "title": "Input", "detail": f"1 job description, {cand.filename}"},
        {
            "step": "2",
            "title": "Text extracted",
            "detail": f"{cand.char_count} chars read"
            + (f" ({len(cand.warnings)} warnings)" if cand.warnings else " with no warnings"),
        },
        {
            "step": "3",
            "title": "Requirements",
            "detail": f"{len(jd.required_skills)} required, {len(jd.preferred_skills)} preferred, experience & education",
        },
        {
            "step": "4",
            "title": "Passages considered",
            "detail": f"{passage_count} passages across {', '.join(cand.sections.keys()) or 'none'}",
        },
        {
            "step": "5",
            "title": "Semantic similarity",
            "detail": f"Mean best-passage cosine similarity: {avg_sim:.2f}",
        },
        {
            "step": "6",
            "title": "Matching",
            "detail": (
                f"{ev_counts['demonstrated']} demonstrated, {ev_counts['listed']} listed, "
                f"{ev_counts['related']} related, {ev_counts['not_found']} not found"
            ),
        },
        {
            "step": "7",
            "title": "Component scores",
            "detail": (
                f"{cand.score.required_skills:g} + {cand.score.preferred_skills:g} + "
                f"{cand.score.semantic_relevance:g} + {cand.score.experience:g} + {cand.score.education:g}"
            ),
        },
        {
            "step": "8",
            "title": "Ranking",
            "detail": f"{cand.score.total:g} is rank {cand.rank} of {total_ranked} scored"
            if cand.rank
            else "Not ranked due to extraction failure",
        },
        {
            "step": "9",
            "title": "Limitations",
            "detail": "Relevance score only; skill credit does not measure depth. Human review required.",
        },
    ]


def compare_candidates(a: CandidateResult, b: CandidateResult) -> dict[str, Any]:
    """Produce a transparent, row-by-row comparison explaining why A and B differ."""
    ev_a = {e.req_id: e for e in a.evidence}
    ev_b = {e.req_id: e for e in b.evidence}
    all_reqs = list(ev_a.values()) if ev_a else list(ev_b.values())

    rows: list[dict[str, Any]] = []
    for req in all_reqs:
        ea = ev_a.get(req.req_id)
        eb = ev_b.get(req.req_id)
        pa = ea.earned_points if ea else 0.0
        pb = eb.earned_points if eb else 0.0
        delta = round(pa - pb, 2)
        sa = ea.status if ea else "not_found"
        sb = eb.status if eb else "not_found"

        if sa == sb:
            diff_note = f"Both {sa.replace('_', ' ')}"
        else:
            diff_note = f"{a.candidate_id}: {sa.replace('_', ' ')} vs {b.candidate_id}: {sb.replace('_', ' ')}"

        rows.append(
            {
                "requirement": req.requirement,
                "category": req.category,
                "a_status": sa,
                "b_status": sb,
                "a_points": pa,
                "b_points": pb,
                "delta": delta,
                "note": diff_note,
            }
        )

    # Add Semantic, Experience, Education rows
    sem_delta = round(a.score.semantic_relevance - b.score.semantic_relevance, 2)
    rows.append(
        {
            "requirement": "Semantic relevance",
            "category": "semantic",
            "a_status": f"{a.score.details.get('avg_raw_cosine_similarity', 0):.2f} -> {a.score.semantic_relevance:g}",
            "b_status": f"{b.score.details.get('avg_raw_cosine_similarity', 0):.2f} -> {b.score.semantic_relevance:g}",
            "a_points": a.score.semantic_relevance,
            "b_points": b.score.semantic_relevance,
            "delta": sem_delta,
            "note": "Normalized passage similarity x 25",
        }
    )

    exp_delta = round(a.score.experience - b.score.experience, 2)
    exp_a_str = f"{a.documented_experience_years:g} yrs -> {a.score.experience:g}" if a.documented_experience_years is not None else f"Unknown -> {a.score.experience:g}"
    exp_b_str = f"{b.documented_experience_years:g} yrs -> {b.score.experience:g}" if b.documented_experience_years is not None else f"Unknown -> {b.score.experience:g}"
    rows.append(
        {
            "requirement": "Experience",
            "category": "experience",
            "a_status": exp_a_str,
            "b_status": exp_b_str,
            "a_points": a.score.experience,
            "b_points": b.score.experience,
            "delta": exp_delta,
            "note": "Documented relevant experience",
        }
    )

    edu_delta = round(a.score.education - b.score.education, 2)
    rows.append(
        {
            "requirement": "Education",
            "category": "education",
            "a_status": f"{'Meets' if a.score.education > 0 else 'Not found'} -> {a.score.education:g}",
            "b_status": f"{'Meets' if b.score.education > 0 else 'Not found'} -> {b.score.education:g}",
            "a_points": a.score.education,
            "b_points": b.score.education,
            "delta": edu_delta,
            "note": "Stated degree requirement",
        }
    )

    total_diff = round(a.score.total - b.score.total, 2)
    component_diffs = {
        "required": round(a.score.required_skills - b.score.required_skills, 2),
        "preferred": round(a.score.preferred_skills - b.score.preferred_skills, 2),
        "semantic": sem_delta,
        "experience": exp_delta,
        "education": edu_delta,
    }
    labels = {
        "required": "Required Skills",
        "preferred": "Preferred Skills",
        "semantic": "Semantic Relevance",
        "experience": "Experience",
        "education": "Education",
    }

    # Orient positive/negative drivers relative to the higher-scoring candidate (None on tie)
    sign = 1.0 if total_diff >= 0 else -1.0
    winner_id = None if total_diff == 0 else (a.candidate_id if total_diff > 0 else b.candidate_id)
    loser_id = None if total_diff == 0 else (b.candidate_id if total_diff > 0 else a.candidate_id)

    positive_drivers = sorted(
        [
            {"component": labels[k], "delta": round(v * sign, 2)}
            for k, v in component_diffs.items()
            if round(v * sign, 2) > 0
        ],
        key=lambda x: -x["delta"],
    )
    negative_drivers = sorted(
        [
            {"component": labels[k], "delta": round(v * sign, 2)}
            for k, v in component_diffs.items()
            if round(v * sign, 2) < 0
        ],
        key=lambda x: x["delta"],
    )

    if total_diff == 0:
        headline_reason = f"{a.candidate_id} and {b.candidate_id} have identical total scores ({a.score.total})."
    elif positive_drivers:
        top = positive_drivers[0]
        headline_reason = (
            f"{winner_id} leads {loser_id} by {abs(total_diff):g} pts, driven primarily by "
            f"{top['component']} (+{top['delta']:g} pts)."
        )
    else:
        headline_reason = f"{winner_id} and {loser_id} differ by {abs(total_diff):g} pts."

    return {
        "candidate_a": a.candidate_id,
        "candidate_b": b.candidate_id,
        "a_rank": a.rank,
        "b_rank": b.rank,
        "a_total": a.score.total,
        "b_total": b.score.total,
        "total_diff": total_diff,
        "winner_id": winner_id,
        "loser_id": loser_id,
        "headline_reason": headline_reason,
        "positive_drivers": positive_drivers,
        "negative_drivers": negative_drivers,
        "component_diffs": component_diffs,
        "rows": rows,
    }
