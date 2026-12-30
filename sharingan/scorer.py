"""Transparent, deterministic 100-point scoring engine with centralized weights."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from sharingan.models import EvidenceEntry, JobDescription, ScoreBreakdown


@dataclass
class ScoringConfig:
    """Centralized scoring weights and normalization parameters."""

    weight_required: float = 50.0
    weight_preferred: float = 10.0
    weight_semantic: float = 25.0
    weight_experience: float = 10.0
    weight_education: float = 5.0

    credit_demonstrated: float = 1.0
    credit_listed: float = 0.7
    credit_unreliable: float = 0.7  # Found in text with layout warning; flagged for human review
    credit_related: float = 0.0
    credit_not_found: float = 0.0

    semantic_floor: float = 0.20
    semantic_span: float = 0.50


def _credit_for_status(status: str, cfg: ScoringConfig) -> float:
    if status == "demonstrated":
        return cfg.credit_demonstrated
    if status == "listed":
        return cfg.credit_listed
    if status == "unreliable":
        return cfg.credit_unreliable
    if status == "related":
        return cfg.credit_related
    return cfg.credit_not_found


def _education_matches(education_found: list[str], requirement: str | None) -> bool:
    """Evaluate stated education requirement without considering institution prestige."""
    if not requirement:
        return True
    if not education_found:
        return False

    req_low = requirement.lower()
    raw_joined = " ".join(education_found)

    has_bachelor = bool(
        re.search(
            r"(?i:\b(?:bachelor(?:'s)?|b\.?\s*tech|b\.?\s*sc)\b|\b(?:b\.\s*e|b\.\s*s)\.)"
            r"|\b(?:B\.E|B\.S)\b"
            r"|\b(?:BE|BS)\b(?=\s*(?:\(|[-,]|\s+in\s+[A-Z]|\s+(?:CSE|AI|IT|ECE|CS|DS|Computer|Data|Artificial|Machine|Math|Engineering|Science)\b))",
            raw_joined,
        )
    )
    has_master_or_phd = bool(
        re.search(
            r"(?i:\b(?:master(?:'s)?|m\.?\s*tech|m\.?\s*sc|m\.?\s*c\.?\s*a|ph\.?\s*d)\b|\b(?:m\.\s*e|m\.\s*s)\.)"
            r"|\b(?:M\.E|M\.S)\b"
            r"|\b(?:MS|ME)\b(?=\s*(?:\(|[-,]|\s+in\s+[A-Z]|\s+(?:CSE|AI|IT|ECE|CS|DS|Computer|Data|Artificial|Machine|Math|Engineering|Science)\b))",
            raw_joined,
        )
    )

    wants_bachelor = bool(re.search(r"\b(?:bachelor|b\.?\s*tech|b\.?\s*e|b\.?\s*s)\b", req_low))
    wants_master = bool(re.search(r"\b(?:master|m\.?\s*tech|m\.?\s*s|ph\.?\s*d|phd)\b", req_low))

    # Preserve OR condition (e.g., "Bachelor's or Master's degree")
    if wants_bachelor and wants_master:
        return has_bachelor or has_master_or_phd
    if wants_master:
        return has_master_or_phd
    if wants_bachelor:
        return has_bachelor or has_master_or_phd
    return bool(education_found)


def score_candidate(
    evidence: list[EvidenceEntry],
    semantic_matches: list[tuple[str, str, float]],
    documented_experience_years: float | None,
    education_found: list[str],
    jd: JobDescription,
    config: ScoringConfig | None = None,
) -> ScoreBreakdown:
    """Calculate inspectable 100-point relevance score and per-requirement contributions."""
    cfg = config or ScoringConfig()

    req_entries = [e for e in evidence if e.category == "required"]
    pref_entries = [e for e in evidence if e.category == "preferred"]

    # 1. Required skills (50 pts)
    if req_entries:
        per_req_max = cfg.weight_required / len(req_entries)
        for entry in req_entries:
            entry.credit = _credit_for_status(entry.status, cfg)
            entry.max_points = round(per_req_max, 2)
            entry.earned_points = round(entry.credit * per_req_max, 2)
        req_score = round(sum(e.credit for e in req_entries) / len(req_entries) * cfg.weight_required, 2)
    else:
        req_score = 0.0

    # 2. Preferred skills (10 pts)
    if pref_entries:
        per_pref_max = cfg.weight_preferred / len(pref_entries)
        for entry in pref_entries:
            entry.credit = _credit_for_status(entry.status, cfg)
            entry.max_points = round(per_pref_max, 2)
            entry.earned_points = round(entry.credit * per_pref_max, 2)
        pref_score = round(sum(e.credit for e in pref_entries) / len(pref_entries) * cfg.weight_preferred, 2)
    else:
        pref_score = 0.0

    # 3. Semantic relevance (25 pts)
    if semantic_matches:
        sims = [sim for _, _, sim in semantic_matches]
        norm_sims = [float(np.clip((s - cfg.semantic_floor) / cfg.semantic_span, 0.0, 1.0)) for s in sims]
        avg_raw_sim = float(np.mean(sims))
        avg_norm_sim = float(np.mean(norm_sims))
        sem_score = round(avg_norm_sim * cfg.weight_semantic, 2)
    else:
        avg_raw_sim = 0.0
        avg_norm_sim = 0.0
        sem_score = 0.0

    # 4. Experience relevance (10 pts)
    if jd.required_experience_years and jd.required_experience_years > 0:
        if documented_experience_years is not None:
            ratio = min(documented_experience_years / jd.required_experience_years, 1.0)
            exp_score = round(ratio * cfg.weight_experience, 2)
        else:
            exp_score = 0.0
    else:
        # No experience requirement stated in JD; award full weight only if experience is documented, else 0
        exp_score = cfg.weight_experience if (documented_experience_years or 0) > 0 else 0.0

    # 5. Education relevance (5 pts)
    edu_met = _education_matches(education_found, jd.education_requirement)
    edu_score = cfg.weight_education if edu_met else 0.0

    total = round(req_score + pref_score + sem_score + exp_score + edu_score, 2)

    return ScoreBreakdown(
        required_skills=req_score,
        preferred_skills=pref_score,
        semantic_relevance=sem_score,
        experience=exp_score,
        education=edu_score,
        total=total,
        weights={
            "required_skills": cfg.weight_required,
            "preferred_skills": cfg.weight_preferred,
            "semantic_relevance": cfg.weight_semantic,
            "experience": cfg.weight_experience,
            "education": cfg.weight_education,
        },
        details={
            "avg_raw_cosine_similarity": round(avg_raw_sim, 4),
            "avg_normalized_similarity": round(avg_norm_sim, 4),
            "semantic_floor": cfg.semantic_floor,
            "semantic_span": cfg.semantic_span,
            "documented_experience_years": documented_experience_years,
            "required_experience_years": jd.required_experience_years,
            "education_met": edu_met,
            "top_semantic_matches": [
                {"jd_passage": jp, "resume_passage": rp, "similarity": round(sim, 4)}
                for jp, rp, sim in sorted(semantic_matches, key=lambda x: x[2], reverse=True)[:5]
            ],
        },
    )
