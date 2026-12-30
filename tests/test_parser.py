"""Tests for PDF, DOCX, and TXT document parsing and failure diagnostics."""

from __future__ import annotations

from pathlib import Path

from sharingan.parser import parse_resume
from tests.conftest import RESUMES_DIR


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


def test_missing_and_empty_txt_files_fail_safely(tmp_path: Path) -> None:
    missing = parse_resume(tmp_path / "does_not_exist.pdf")
    assert missing.status == "failed"
    assert missing.stopped_at == "Parse"
    assert missing.needs_review is True

    empty_txt = tmp_path / "empty.txt"
    empty_txt.write_text("   ", encoding="utf-8")
    empty_doc = parse_resume(empty_txt)
    assert empty_doc.status == "failed"
    assert empty_doc.stopped_at == "Parse"
