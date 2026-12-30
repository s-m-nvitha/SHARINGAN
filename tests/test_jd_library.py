"""Tests for the Job Description Library and per-JD screening run isolation."""

from __future__ import annotations

from pathlib import Path

import pytest

from sharingan.embeddings import EmbeddingEngine
from sharingan.jd_library import JDLibrary
from sharingan.jd_processor import load_skills_taxonomy
from sharingan.pipeline import run_screening
from tests.conftest import RESUMES_DIR, SKILLS_PATH


def test_jd_library_multi_jd_workflow_and_isolation(tmp_path: Path, shared_engine: EmbeddingEngine) -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    lib = JDLibrary(tmp_path / "jd_library.json", skills_tax)

    summaries = lib.list_summaries()
    assert len(summaries) == 5
    assert all(s["is_sample"] for s in summaries)

    custom = lib.create_jd(
        "Role: Backend Python Engineer\nRequired Skills:\n- Python\n- FastAPI\n- SQL\n",
        title="Backend Python Engineer",
        department="Platform",
    )
    lib.update_jd(custom["id"], department="Platform Core")
    assert lib.entries[custom["id"]]["department"] == "Platform Core"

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
    assert res1["candidates"][0].score.total != res2["candidates"][0].score.total


def test_jd_library_prevents_deleting_last_jd(tmp_path: Path) -> None:
    skills_tax, _ = load_skills_taxonomy(SKILLS_PATH)
    lib = JDLibrary(tmp_path / "jd_library.json", skills_tax)
    ids = list(lib.entries.keys())
    for jd_id in ids[:-1]:
        lib.delete_jd(jd_id)
    with pytest.raises(ValueError, match="last remaining"):
        lib.delete_jd(ids[-1])
