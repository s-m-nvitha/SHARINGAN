"""Tests for transparent 100-point scoring, education matching, and name-swap invariance."""

from __future__ import annotations

from pathlib import Path

import pytest

from sharingan.embeddings import EmbeddingEngine
from sharingan.extractor import extract_education
from sharingan.pipeline import run_screening
from sharingan.scorer import _education_matches
from tests.conftest import JD_PATH, SKILLS_PATH


def test_name_swap_invariance(tmp_path: Path, shared_engine: EmbeddingEngine) -> None:
    jd_text = JD_PATH.read_text(encoding="utf-8")
    body = """
SUMMARY
Junior ML Engineer with Python and PyTorch experience.
EXPERIENCE
ML Intern, Acme AI (Jan 2024 - Feb 2025)
- Built Scikit-learn and PyTorch models in Python.
- Queried SQL databases and used Git.
EDUCATION
B.Tech in Computer Science
"""
    r1 = tmp_path / "cand_a.txt"
    r2 = tmp_path / "cand_b.txt"
    r1.write_text("Aarav Sharma\naarav@example.com\n+91-9876543210\n" + body, encoding="utf-8")
    r2.write_text("Zoya Khan\nzoya@example.org\n+91-9123456789\n" + body, encoding="utf-8")

    res = run_screening(jd_text, [r1, r2], SKILLS_PATH, embedding_engine=shared_engine)
    scores = [c.score.total for c in res["candidates"]]
    assert scores[0] == scores[1]


@pytest.mark.parametrize(
    "degree",
    [
        "BE CSE",
        "BE - Artificial Intelligence",
        "BE, Computer Science",
        "B.E. Computer Science",
        "B.Tech in CSE",
        "B.Sc in Physics",
        "BS in Mathematics",
        "ME in Software",
        "M.E. (AI)",
        "MS in Data Science",
        "M.Tech in ML",
        "M.Sc in Statistics",
        "MCA",
        "Ph.D. in Computer Science",
    ],
)
def test_education_or_condition_and_all_degree_variants(degree: str) -> None:
    found, _ = extract_education({"education": [degree]}, degree)
    assert found, f"Failed to extract degree: {degree}"
    assert _education_matches(found, "Bachelor's or Master's degree in Computer Science, AI, or Machine Learning.")


@pytest.mark.parametrize("text", ["MS Excel", "20 ms latency", "I want to be a developer."])
def test_ordinary_phrases_rejected_by_education_extraction_and_matcher(text: str) -> None:
    found, _ = extract_education({}, text)
    assert found == []
    assert _education_matches(found, "Bachelor's or Master's degree in Computer Science, AI, or Machine Learning.") is False
    assert _education_matches([text], "Master's degree in Computer Science") is False
