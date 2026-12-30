"""Tests for skill/alias matching, negation, JD semantic passages, and ONNX embeddings."""

from __future__ import annotations

import numpy as np

from sharingan.embeddings import EmbeddingEngine
from sharingan.jd_processor import load_skills_taxonomy, process_job_description
from sharingan.matcher import is_negated_mention
from sharingan.pipeline import run_screening
from tests.conftest import JD_PATH, RESUMES_DIR, SKILLS_PATH


def test_onnx_or_st_backend_and_384d_embeddings(shared_engine: EmbeddingEngine) -> None:
    vecs = shared_engine.encode(
        [
            "Experience developing REST APIs.",
            "Built backend services using FastAPI.",
        ]
    )
    assert shared_engine.backend_name in ("onnxruntime", "sentence_transformers")
    assert vecs.shape == (2, 384)
    norms = np.linalg.norm(vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4)
    unrelated = shared_engine.encode(["Managed social media marketing and SEO campaigns."])
    sim_related = float(vecs[0] @ vecs[1])
    sim_unrelated = float(vecs[0] @ unrelated[0])
    assert sim_related > sim_unrelated


def test_java_vs_javascript_distinction() -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    jd = process_job_description("Required Skills:\n- Java\n", skills_tax)
    assert "Java" in jd.required_skills
    assert "JavaScript" not in jd.required_skills


def test_negation_handling() -> None:
    assert is_negated_mention("Note: No experience with Docker or PyTorch yet.", "Docker") is True
    assert is_negated_mention("Note: No experience with Docker or PyTorch yet.", "PyTorch") is True
    assert is_negated_mention("Built inference endpoints with Docker containers.", "Docker") is False


def test_more_negation_forms() -> None:
    assert is_negated_mention("I have no Python experience", "Python")
    assert is_negated_mention("Not experienced in Docker", "Docker")
    assert is_negated_mention("Yet to learn PyTorch", "PyTorch")
    assert not is_negated_mention("No experience with Java, but 3 years of Python", "Python")


def test_jd_semantic_passages_keep_short_skills_and_skip_headings() -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    jd = process_job_description(
        "Role: ML Intern\nRequired Skills:\n- Python\n- SQL\nPreferred Skills:\n- Docker\n",
        skills_tax,
    )
    low_passages = [p.lower() for p in jd.semantic_passages]
    assert "required skills" not in low_passages
    assert "preferred skills" not in low_passages
    assert any("python" in p for p in low_passages)
    assert any("sql" in p for p in low_passages)
    assert any("docker" in p for p in low_passages)


def test_paraphrased_related_negated_and_keyword_stuffing(shared_engine: EmbeddingEngine) -> None:
    jd_text = JD_PATH.read_text(encoding="utf-8")
    resume_paths = sorted(p for p in RESUMES_DIR.iterdir() if p.is_file())
    result = run_screening(jd_text, resume_paths, SKILLS_PATH, embedding_engine=shared_engine)
    by_id = {c.candidate_id: c for c in result["candidates"]}

    # C-002: paraphrased skills (sklearn, torch, PostgreSQL, Hugging Face transformers)
    ev_c002 = {e.requirement: e for e in by_id["C-002"].evidence}
    assert ev_c002["Scikit-learn"].status == "demonstrated"
    assert ev_c002["PyTorch"].status == "demonstrated"
    assert ev_c002["SQL"].status == "demonstrated"
    assert ev_c002["NLP"].status == "demonstrated"

    # C-003: Podman is related to Docker (0 exact credit)
    ev_c003 = {e.requirement: e for e in by_id["C-003"].evidence}
    assert ev_c003["Docker"].status == "related"
    assert ev_c003["Docker"].earned_points == 0.0

    # C-006: TensorFlow is related to PyTorch (0 exact credit)
    ev_c006 = {e.requirement: e for e in by_id["C-006"].evidence}
    assert ev_c006["PyTorch"].status == "related"
    assert ev_c006["PyTorch"].earned_points == 0.0

    # C-005: Negated Docker & PyTorch must be not_found
    ev_c005 = {e.requirement: e for e in by_id["C-005"].evidence}
    assert ev_c005["Docker"].status == "not_found"
    assert ev_c005["PyTorch"].status == "not_found"

    # C-004 (keyword-stuffed) must not outrank demonstrated candidates
    assert by_id["C-001"].score.total > by_id["C-004"].score.total
    assert by_id["C-002"].score.total > by_id["C-004"].score.total
    assert by_id["C-008"].score.total > by_id["C-004"].score.total
    assert by_id["C-004"].score.experience == 0.0
