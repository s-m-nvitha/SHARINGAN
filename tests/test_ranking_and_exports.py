"""Tests for ranking, evidence grounding, audit reporting, comparison drivers, and CSV/JSON exports."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from sharingan.embeddings import EmbeddingEngine
from sharingan.explanations import compare_candidates
from sharingan.exporter import export_csv, export_json
from sharingan.models import CandidateResult, ScoreBreakdown
from sharingan.pipeline import run_screening
from tests.conftest import JD_PATH, RESUMES_DIR, SKILLS_PATH


def test_end_to_end_scoring_evidence_grounding_and_exports(tmp_path: Path, shared_engine: EmbeddingEngine) -> None:
    jd_text = JD_PATH.read_text(encoding="utf-8")
    resume_paths = sorted(p for p in RESUMES_DIR.iterdir() if p.is_file())
    assert len(resume_paths) >= 12

    result = run_screening(
        jd_text=jd_text,
        resume_paths=resume_paths,
        skills_yaml_path=SKILLS_PATH,
        embedding_engine=shared_engine,
    )
    candidates = result["candidates"]
    jd = result["job_description"]

    ranked = [c for c in candidates if c.rank is not None]
    unranked = [c for c in candidates if c.rank is None]
    assert len(ranked) == 10
    assert len(unranked) == 2

    for c in ranked:
        s = c.score
        component_sum = round(
            s.required_skills + s.preferred_skills + s.semantic_relevance + s.experience + s.education,
            2,
        )
        assert abs(component_sum - s.total) < 0.05

        req_pts = sum(e.earned_points for e in c.evidence if e.category == "required")
        pref_pts = sum(e.earned_points for e in c.evidence if e.category == "preferred")
        assert abs(req_pts - s.required_skills) < 0.15
        assert abs(pref_pts - s.preferred_skills) < 0.15

        for ev in c.evidence:
            if ev.status in ("demonstrated", "listed", "related"):
                assert ev.evidence in c.redacted_text

    csv_file = export_csv(candidates, tmp_path / "ranked.csv")
    json_file = export_json(candidates, jd, tmp_path / "ranked.json")

    df = pd.read_csv(csv_file)
    payload = json.loads(json_file.read_text(encoding="utf-8"))
    assert len(df) == len(payload["candidates"]) == len(candidates)

    for row, cand_json in zip(df.to_dict(orient="records"), payload["candidates"]):
        assert row["candidate_id"] == cand_json["candidate_id"]
        assert abs(float(row["total"]) - float(cand_json["score"]["total"])) < 0.01


def test_audit_report_flags_failed_and_partial_documents(shared_engine: EmbeddingEngine) -> None:
    jd_text = JD_PATH.read_text(encoding="utf-8")
    resume_paths = sorted(p for p in RESUMES_DIR.iterdir() if p.is_file())
    result = run_screening(jd_text, resume_paths, SKILLS_PATH, embedding_engine=shared_engine)
    audit = result["audit"]

    assert audit["total_files"] == 12
    assert audit["failed_count"] == 2
    assert audit["ranked_count"] == 10
    by_id = {item["candidate_id"]: item for item in audit["needs_review_items"]}
    assert {"C-010", "C-011", "C-012"}.issubset(by_id.keys())

    assert by_id["C-010"]["status"] == "partial"
    assert by_id["C-010"]["error"] is None
    assert any("layout" in w.lower() for w in by_id["C-010"]["warnings"])

    assert by_id["C-011"]["status"] == "failed"
    assert by_id["C-011"]["error"] == "Scanned image: no selectable text"
    assert any("scanned pdf" in r.lower() for r in by_id["C-011"]["review_reasons"])

    assert by_id["C-012"]["status"] == "failed"
    assert "damaged or invalid docx" in (by_id["C-012"]["error"] or "").lower()
    assert any("docx could not be opened" in r.lower() for r in by_id["C-012"]["review_reasons"])


def test_compare_explanation_positive_and_negative_drivers() -> None:
    cand_a = CandidateResult(
        candidate_id="C-A",
        filename="a.pdf",
        rank=1,
        score=ScoreBreakdown(
            required_skills=40.0,
            preferred_skills=10.0,
            semantic_relevance=10.0,
            experience=10.0,
            education=5.0,
            total=75.0,
        ),
    )
    cand_b = CandidateResult(
        candidate_id="C-B",
        filename="b.pdf",
        rank=2,
        score=ScoreBreakdown(
            required_skills=40.0,
            preferred_skills=0.0,
            semantic_relevance=18.0,
            experience=5.0,
            education=5.0,
            total=68.0,
        ),
    )
    comp = compare_candidates(cand_a, cand_b)
    assert comp["winner_id"] == "C-A"
    assert comp["total_diff"] == 7.0
    pos_names = [d["component"] for d in comp["positive_drivers"]]
    neg_names = [d["component"] for d in comp["negative_drivers"]]
    assert pos_names == ["Preferred Skills", "Experience"]
    assert neg_names == ["Semantic Relevance"]
    assert "Preferred Skills" in comp["headline_reason"]
    assert "Semantic Relevance" not in comp["headline_reason"]

    cand_tie = CandidateResult(
        candidate_id="C-T",
        filename="t.pdf",
        rank=2,
        score=ScoreBreakdown(
            required_skills=50.0,
            preferred_skills=0.0,
            semantic_relevance=10.0,
            experience=10.0,
            education=5.0,
            total=75.0,
        ),
    )
    tie = compare_candidates(cand_a, cand_tie)
    assert tie["total_diff"] == 0.0
    assert tie["winner_id"] is None
    assert tie["loser_id"] is None
    assert "identical" in tie["headline_reason"].lower()
    assert len(tie["positive_drivers"]) > 0 and len(tie["negative_drivers"]) > 0
