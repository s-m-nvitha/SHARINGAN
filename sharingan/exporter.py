"""CSV and JSON exporters for ranked screening results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from sharingan.models import CandidateResult, JobDescription


def build_csv_rows(candidates: list[CandidateResult]) -> list[dict[str, Any]]:
    """Build flat rows for ranked CSV export."""
    rows: list[dict[str, Any]] = []
    for c in candidates:
        rows.append(
            {
                "rank": c.rank if c.rank is not None else "UNRANKED",
                "candidate_id": c.candidate_id,
                "filename": c.filename,
                "total": c.score.total,
                "required": c.score.required_skills,
                "preferred": c.score.preferred_skills,
                "semantic": c.score.semantic_relevance,
                "experience": c.score.experience,
                "education": c.score.education,
                "extraction_status": c.extraction_status,
                "review_flag": c.needs_review,
                "summary": c.explanation_summary,
            }
        )
    return rows


def export_csv(candidates: list[CandidateResult], output_path: str | Path) -> Path:
    """Write ranked candidate scores to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(build_csv_rows(candidates))
    df.to_csv(path, index=False)
    return path


def build_json_payload(candidates: list[CandidateResult], jd: JobDescription) -> dict[str, Any]:
    """Build complete reproducible JSON export payload."""
    return {
        "project": "SHARINGAN",
        "disclaimer": (
            "Relevance scores reflect alignment with the configured job requirements and weights, "
            "not hiring probability or future performance. Human review is required."
        ),
        "job_description": {
            "title": jd.title,
            "required_skills": jd.required_skills,
            "preferred_skills": jd.preferred_skills,
            "required_experience_years": jd.required_experience_years,
            "education_requirement": jd.education_requirement,
        },
        "candidates": [c.to_dict() for c in candidates],
    }


def export_json(
    candidates: list[CandidateResult],
    jd: JobDescription,
    output_path: str | Path,
) -> Path:
    """Write detailed candidate evaluations and evidence ledger to JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_json_payload(candidates, jd)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path
