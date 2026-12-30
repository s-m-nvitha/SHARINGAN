"""Shared pytest fixtures and repository paths for SHARINGAN tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from sharingan.embeddings import EmbeddingEngine

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SKILLS_PATH = DATA_DIR / "skills.yaml"
JD_PATH = DATA_DIR / "job_description.txt"
RESUMES_DIR = DATA_DIR / "sample_resumes"


@pytest.fixture(scope="module")
def shared_engine() -> EmbeddingEngine:
    return EmbeddingEngine()
