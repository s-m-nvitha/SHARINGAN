"""Comprehensive automated tests for SHARINGAN's parsing, matching, scoring, ranking, and exports."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sharingan.embeddings import EmbeddingEngine
from sharingan.explanations import compare_candidates
from sharingan.exporter import export_csv, export_json
from sharingan.extractor import extract_education, extract_experience_years, segment_sections
from sharingan.jd_library import JDLibrary
from sharingan.jd_processor import load_skills_taxonomy, process_job_description
from sharingan.matcher import is_negated_mention
from sharingan.models import CandidateResult, ScoreBreakdown
from sharingan.parser import parse_resume
from sharingan.pipeline import run_screening
from sharingan.scorer import _education_matches

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SKILLS_PATH = DATA_DIR / "skills.yaml"
JD_PATH = DATA_DIR / "job_description.txt"
RESUMES_DIR = DATA_DIR / "sample_resumes"


@pytest.fixture(scope="module")
def shared_engine() -> EmbeddingEngine:
    return EmbeddingEngine()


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
    # Paraphrased backend/API sentences should have higher similarity than unrelated marketing text
    unrelated = shared_engine.encode(["Managed social media marketing and SEO campaigns."])
    sim_related = float(vecs[0] @ vecs[1])
    sim_unrelated = float(vecs[0] @ unrelated[0])
    assert sim_related > sim_unrelated


def test_parse_pdf_docx_txt_and_failures(tmp_path: Path) -> None:
    pdf_doc = parse_resume(RESUMES_DIR / "resume_C-001.pdf")
    assert pdf_doc.status == "success"
    assert pdf_doc.char_count > 100

    docx_doc = parse_resume(RESUMES_DIR / "resume_C-008.docx")
    assert docx_doc.status == "success"
    assert "FastAPI" in docx_doc.text  # extracted from DOCX table

    txt_doc = parse_resume(RESUMES_DIR / "resume_C-004.txt")
    assert txt_doc.status == "success"

    scanned = parse_resume(RESUMES_DIR / "resume_C-011.pdf")
    assert scanned.status == "failed"
    assert scanned.stopped_at == "Parse"
    assert scanned.needs_review is True

    corrupted = parse_resume(RESUMES_DIR / "resume_C-012.docx")
    assert corrupted.status == "failed"
    assert corrupted.stopped_at == "Parse"

    bad_ext = tmp_path / "resume.xyz"
    bad_ext.write_text("hello world", encoding="utf-8")
    unsupported = parse_resume(bad_ext)
    assert unsupported.status == "failed"


def test_java_vs_javascript_distinction() -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    jd = process_job_description("Required Skills:\n- Java\n", skills_tax)
    assert "Java" in jd.required_skills
    assert "JavaScript" not in jd.required_skills


def test_negation_handling() -> None:
    assert is_negated_mention("Note: No experience with Docker or PyTorch yet.", "Docker") is True
    assert is_negated_mention("Note: No experience with Docker or PyTorch yet.", "PyTorch") is True
    assert is_negated_mention("Built inference endpoints with Docker containers.", "Docker") is False


def test_experience_dates_and_missing_dates() -> None:
    sec_with_dates = segment_sections("EXPERIENCE\nIntern, Lab (Jan 2024 - Dec 2024)\nBuilt models.")
    years, warnings = extract_experience_years(sec_with_dates)
    assert years is not None and years >= 0.9
    assert not warnings

    sec_no_dates = segment_sections("EXPERIENCE\nData Analyst, RetailMetrics\nBuilt models.")
    years_missing, warnings_missing = extract_experience_years(sec_no_dates)
    assert years_missing is None
    assert len(warnings_missing) == 1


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

        # Per-skill earned_points sum matches component totals
        req_pts = sum(e.earned_points for e in c.evidence if e.category == "required")
        pref_pts = sum(e.earned_points for e in c.evidence if e.category == "preferred")
        assert abs(req_pts - s.required_skills) < 0.15
        assert abs(pref_pts - s.preferred_skills) < 0.15

        # Every matched evidence excerpt genuinely exists in the candidate's redacted resume text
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


def test_jd_library_multi_jd_workflow_and_isolation(tmp_path: Path, shared_engine: EmbeddingEngine) -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    lib = JDLibrary(tmp_path / "jd_library.json", skills_tax)

    # 5 built-in sample JDs exist
    summaries = lib.list_summaries()
    assert len(summaries) == 5
    assert all(s["is_sample"] for s in summaries)

    # Create a custom JD and edit it
    custom = lib.create_jd(
        "Role: Backend Python Engineer\nRequired Skills:\n- Python\n- FastAPI\n- SQL\n",
        title="Backend Python Engineer",
        department="Platform",
    )
    lib.update_jd(custom["id"], department="Platform Core")
    assert lib.entries[custom["id"]]["department"] == "Platform Core"

    # Screen the same resumes against two different JDs and confirm isolated runs
    resume_paths = [
        RESUMES_DIR / "resume_C-001.pdf",
        RESUMES_DIR / "resume_C-005.txt",
    ]
    jd1_text = lib.entries["jd_sample_jml"]["job_description"]["raw_text"]
    jd2_text = lib.entries["jd_sample_pydev"]["job_description"]["raw_text"]

    res1 = run_screening(jd1_text, resume_paths, SKILLS_PATH, embedding_engine=shared_engine)
    res2 = run_screening(jd2_text, resume_paths, SKILLS_PATH, embedding_engine=shared_engine)

    run1 = lib.record_run("jd_sample_jml", [c.to_dict() for c in res1["candidates"]], res1["heatmap"], res1["audit"])
    run2 = lib.record_run("jd_sample_pydev", [c.to_dict() for c in res2["candidates"]], res2["heatmap"], res2["audit"])

    assert run1["jd_id"] == "jd_sample_jml"
    assert run2["jd_id"] == "jd_sample_pydev"
    assert lib.entries["jd_sample_jml"]["run_count"] == 1
    assert lib.entries["jd_sample_pydev"]["run_count"] == 1
    # Rankings/scores differ across the two JDs
    assert res1["candidates"][0].score.total != res2["candidates"][0].score.total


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


def test_overlapping_experience_and_unrelated_employment() -> None:
    # Overlapping internships: Jan-Jun 2024 (6m) + Mar-Aug 2024 (6m) -> merged 8 months (~0.67 yrs)
    sec_overlap = segment_sections(
        "EXPERIENCE\n"
        "ML Intern, Lab A (Jan 2024 - Jun 2024)\n"
        "- Built Python models.\n"
        "Data Intern, Lab B (Mar 2024 - Aug 2024)\n"
        "- Built SQL pipelines.\n"
    )
    years, _ = extract_experience_years(sec_overlap, jd_skills={"Python", "SQL"})
    assert years is not None and 0.6 <= years <= 0.75

    # Unrelated non-technical employment must receive 0.0 relevant experience
    sec_unrelated = segment_sections(
        "EXPERIENCE\n"
        "Digital Marketing Executive, BrandSpark (Jan 2023 - Dec 2024)\n"
        "- Managed social media campaigns and SEO content.\n"
    )
    rel_years, warnings = extract_experience_years(sec_unrelated, jd_skills={"Python", "PyTorch"})
    assert rel_years == 0.0
    assert any("unrelated" in w.lower() for w in warnings)


def test_education_no_false_positives_on_be_or_ms() -> None:
    text = "SUMMARY\nThe pipeline should be fast and respond in 5 ms.\nSKILLS\nPython, SQL\n"
    sec = segment_sections(text)
    edu, _ = extract_education(sec, text)
    assert edu == []


SKILLS_UNDER_TEST = {"Python", "SQL", "Machine Learning"}


@pytest.mark.parametrize(
    "dates",
    ["01/2024 - 12/2024", "Jan '24 - Dec '24", "Jan. 2024 - Dec. 2024", "Jan - Dec 2024", "January 2024 to December 2024"],
)
def test_common_date_formats(dates: str) -> None:
    sections = segment_sections(f"EXPERIENCE\nML Intern, Lab ({dates})\n- Built Python models.")
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 1.0


@pytest.mark.parametrize("title", ["Digital Marketing Intern", "Sales Associate, AI Model Store"])
def test_unrelated_roles_earn_no_experience(title: str) -> None:
    sections = segment_sections(f"EXPERIENCE\n{title} (Jan 2020 - Dec 2024)\n- Ran campaigns.")
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 0.0


def test_title_above_date_line_stays_with_its_role() -> None:
    sections = segment_sections(
        "EXPERIENCE\nSales Associate, Shop\nJan 2020 - Dec 2022\n- Sold phones.\n"
        "ML Intern, Lab\nJan 2024 - Mar 2024\n- Built Python models."
    )
    years, _ = extract_experience_years(sections, SKILLS_UNDER_TEST)
    assert years == 0.25


@pytest.mark.parametrize("line", ["BE in Computer Science", "MS in Data Science", "BS in Mathematics", "b.e. computer science", "M.E. (CSE)"])
def test_degree_forms(line: str) -> None:
    found, _ = extract_education({"education": [line]}, line)
    assert found


@pytest.mark.parametrize("line", ["I want to be a developer", "Cut latency to 20 ms", "Used MS Excel daily"])
def test_ordinary_words_are_not_degrees(line: str) -> None:
    found, _ = extract_education({}, line)
    assert not found


def test_more_negation_forms() -> None:
    assert is_negated_mention("I have no Python experience", "Python")
    assert is_negated_mention("Not experienced in Docker", "Docker")
    assert is_negated_mention("Yet to learn PyTorch", "PyTorch")
    assert not is_negated_mention("No experience with Java, but 3 years of Python", "Python")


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

    # Tie handling (with offsetting component differences)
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


def test_project_dates_not_counted_as_employment_and_present_date() -> None:
    # Dates inside PROJECTS must not count as formal employment duration
    sec_proj_only = segment_sections(
        "PROJECTS\n"
        "Churn Predictor (Jan 2023 - Dec 2024)\n"
        "- Built Python and Scikit-learn models.\n"
    )
    proj_years, _ = extract_experience_years(sec_proj_only, SKILLS_UNDER_TEST)
    assert proj_years is None

    # "Jan 2024 – Present" with en-dash must resolve to >= 1.0 years
    sec_present = segment_sections(
        "EXPERIENCE\n"
        "ML Engineer, Acme (Jan 2024 – Present)\n"
        "- Built Python and PyTorch pipelines.\n"
    )
    present_years, _ = extract_experience_years(sec_present, SKILLS_UNDER_TEST)
    assert present_years is not None and present_years >= 1.0


@pytest.mark.parametrize("text", ["MS Excel", "20 ms latency", "I want to be a developer."])
def test_ordinary_phrases_rejected_by_education_extraction_and_matcher(text: str) -> None:
    found, _ = extract_education({}, text)
    assert found == []
    assert _education_matches(found, "Bachelor's or Master's degree in Computer Science, AI, or Machine Learning.") is False
    assert _education_matches([text], "Master's degree in Computer Science") is False
