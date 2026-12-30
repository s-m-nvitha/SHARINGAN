"""End-to-end SHARINGAN screening pipeline orchestrator."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from sharingan.audit import build_audit_report
from sharingan.embeddings import EmbeddingEngine
from sharingan.evidence import build_heatmap_matrix
from sharingan.explanations import build_candidate_summary, build_screening_trace
from sharingan.extractor import extract_profile
from sharingan.jd_processor import load_skills_taxonomy, process_job_description
from sharingan.matcher import match_candidate
from sharingan.models import CandidateResult, JobDescription
from sharingan.parser import parse_resume
from sharingan.ranking import rank_candidates
from sharingan.redactor import redact_personal_info
from sharingan.scorer import ScoringConfig, score_candidate


def run_screening(
    jd_text: str,
    resume_paths: Iterable[str | Path],
    skills_yaml_path: str | Path,
    jd_override: JobDescription | None = None,
    embedding_engine: EmbeddingEngine | None = None,
    scoring_config: ScoringConfig | None = None,
) -> dict:
    """Execute the full parse -> redact -> extract -> match -> score -> rank -> explain pipeline."""
    skills_tax, related_tax = load_skills_taxonomy(skills_yaml_path)
    jd = jd_override or process_job_description(jd_text, skills_tax)
    engine = embedding_engine or EmbeddingEngine()
    cfg = scoring_config or ScoringConfig()

    results: list[CandidateResult] = []
    passage_counts: dict[str, int] = {}
    used_ids: set[str] = set()

    for path in resume_paths:
        doc = parse_resume(path)
        base_id, suffix = doc.candidate_id, 2
        while doc.candidate_id in used_ids:
            doc.candidate_id = f"{base_id}-{suffix}"
            suffix += 1
        used_ids.add(doc.candidate_id)
        if doc.status == "failed":
            results.append(
                CandidateResult(
                    candidate_id=doc.candidate_id,
                    filename=doc.filename,
                    rank=None,
                    score=score_candidate([], [], None, [], jd, cfg),
                    extraction_status="failed",
                    char_count=doc.char_count,
                    warnings=doc.warnings,
                    error=doc.error,
                    stopped_at=doc.stopped_at,
                    pipeline_steps=doc.pipeline_steps,
                    needs_review=True,
                    review_reasons=list(doc.warnings) or [doc.error or "Parse failed"],
                )
            )
            passage_counts[doc.candidate_id] = 0
            continue

        redacted = redact_personal_info(doc.text, doc.candidate_id)
        jd_skill_set = set(jd.required_skills + jd.preferred_skills)
        profile = extract_profile(doc, redacted, jd_skills=jd_skill_set)
        evidence, semantic_matches, extracted_skills = match_candidate(
            doc, profile, jd, skills_tax, related_tax, engine
        )
        breakdown = score_candidate(
            evidence=evidence,
            semantic_matches=semantic_matches,
            documented_experience_years=profile.documented_experience_years,
            education_found=profile.education_found,
            jd=jd,
            config=cfg,
        )
        doc.pipeline_steps["score"] = "done"

        review_reasons = list(profile.warnings)
        needs_review = doc.status == "partial" or bool(review_reasons)

        cand = CandidateResult(
            candidate_id=doc.candidate_id,
            filename=doc.filename,
            rank=None,
            score=breakdown,
            evidence=evidence,
            extraction_status=doc.status,
            char_count=doc.char_count,
            warnings=profile.warnings,
            error=doc.error,
            stopped_at=doc.stopped_at,
            pipeline_steps=doc.pipeline_steps,
            documented_experience_years=profile.documented_experience_years,
            education_found=profile.education_found,
            extracted_skills=extracted_skills,
            sections=profile.sections,
            redacted_text=redacted,
            needs_review=needs_review,
            review_reasons=review_reasons,
        )
        cand.explanation_summary = build_candidate_summary(cand, jd)
        results.append(cand)
        passage_counts[cand.candidate_id] = len(profile.passages)

    ranked = rank_candidates(results)
    total_ranked = sum(1 for c in ranked if c.rank is not None)

    for cand in ranked:
        if cand.extraction_status == "failed":
            cand.explanation_summary = build_candidate_summary(cand, jd)
        cand.screening_trace = build_screening_trace(
            cand, jd, total_ranked=total_ranked, passage_count=passage_counts.get(cand.candidate_id, 0)
        )

    return {
        "job_description": jd,
        "candidates": ranked,
        "heatmap": build_heatmap_matrix(ranked, jd),
        "audit": build_audit_report(ranked),
    }
