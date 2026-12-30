"""Document parsing for PDF, DOCX, and TXT resumes with failure & layout diagnostics."""

from __future__ import annotations

import os
import re
from pathlib import Path

from sharingan.models import ParsedDocument

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MIN_TEXT_CHARS = 40
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB safety limit


def derive_candidate_id(filename: str) -> str:
    """Derive a stable anonymized candidate ID from the filename."""
    stem = Path(filename).stem
    match = re.search(r"(C-\d+|CAND_\d+|candidate_\d+)", stem, re.IGNORECASE)
    if match:
        token = match.group(1).upper()
        if token.startswith("CANDIDATE_"):
            num = token.split("_", 1)[1]
            return f"C-{num}"
        return token
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")
    return cleaned[:24] or "CAND_UNKNOWN"


def _detect_jumbled_layout(text: str) -> bool:
    """Heuristic check for two-column PDF text interleaving or fragmented lines."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) < 8:
        return False
    short_lines = sum(1 for ln in lines if len(ln.split()) <= 2)
    # High ratio of 1-2 word fragments often indicates column/table scrambling
    return (short_lines / len(lines)) > 0.62


def _parse_pdf(path: Path) -> tuple[str, list[str], str | None]:
    """Extract text from PDF using PyMuPDF (fitz)."""
    try:
        import pymupdf
    except ImportError as exc:
        return "", [], f"PyMuPDF is not installed: {exc}"

    warnings: list[str] = []
    try:
        with pymupdf.open(str(path)) as doc:
            if doc.page_count == 0:
                return "", ["PDF contains 0 pages."], "Empty PDF document"
            pages_text = []
            for page in doc:
                pages_text.append(page.get_text("text"))
            full_text = "\n".join(pages_text).strip()
            if not full_text or len(full_text) < MIN_TEXT_CHARS:
                return (
                    full_text,
                    ["Scanned PDF or image-only document: no selectable text found."],
                    "Scanned image: no selectable text",
                )
            if _detect_jumbled_layout(full_text):
                warnings.append("Multi-column or fragmented layout detected: text order may be unreliable.")
            return full_text, warnings, None
    except Exception as exc:
        return "", [f"PDF could not be opened: {exc}"], f"Corrupted or unreadable PDF: {exc}"


def _parse_docx(path: Path) -> tuple[str, list[str], str | None]:
    """Extract text from DOCX paragraphs and tables using python-docx."""
    try:
        import docx
    except ImportError as exc:
        return "", [], f"python-docx is not installed: {exc}"

    warnings: list[str] = []
    try:
        document = docx.Document(str(path))
        parts: list[str] = []
        for para in document.paragraphs:
            txt = para.text.strip()
            if txt:
                parts.append(txt)
        for table in document.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    parts.append(" | ".join(row_cells))
        full_text = "\n".join(parts).strip()
        if not full_text or len(full_text) < MIN_TEXT_CHARS:
            return (
                full_text,
                ["DOCX document contains insufficient extractable text."],
                "Empty or near-empty DOCX document",
            )
        return full_text, warnings, None
    except Exception as exc:
        return "", [f"DOCX could not be opened: {exc}"], f"Damaged or invalid DOCX package: {exc}"


def _parse_txt(path: Path) -> tuple[str, list[str], str | None]:
    """Extract text from plain TXT file with UTF-8/latin-1 fallback."""
    warnings: list[str] = []
    try:
        raw = path.read_bytes()
        try:
            full_text = raw.decode("utf-8").strip()
        except UnicodeDecodeError:
            full_text = raw.decode("latin-1", errors="replace").strip()
            warnings.append("File decoded using latin-1 fallback; some characters may differ.")
        if not full_text or len(full_text) < MIN_TEXT_CHARS:
            return (
                full_text,
                ["TXT document is empty or has fewer than 40 characters."],
                "Empty or near-empty TXT document",
            )
        return full_text, warnings, None
    except Exception as exc:
        return "", [f"TXT file could not be read: {exc}"], f"Unreadable TXT file: {exc}"


def parse_resume(file_path: str | Path, candidate_id: str | None = None) -> ParsedDocument:
    """Parse a single resume file and return a structured ParsedDocument."""
    path = Path(file_path)
    filename = path.name
    cid = candidate_id or derive_candidate_id(filename)
    ext = path.suffix.lower()

    pipeline_steps = {
        "upload": "done",
        "parse": "pending",
        "extract": "pending",
        "match": "pending",
        "score": "pending",
        "rank": "pending",
    }

    if not path.exists():
        pipeline_steps["parse"] = "failed"
        return ParsedDocument(
            filename=filename,
            candidate_id=cid,
            file_type=ext.lstrip(".") or "unknown",
            status="failed",
            warnings=["File not found on disk."],
            error="File not found",
            stopped_at="Parse",
            needs_review=True,
            pipeline_steps=pipeline_steps,
        )

    if ext not in SUPPORTED_EXTENSIONS:
        pipeline_steps["parse"] = "failed"
        return ParsedDocument(
            filename=filename,
            candidate_id=cid,
            file_type=ext.lstrip(".") or "unknown",
            status="failed",
            warnings=[f"Unsupported file format '{ext}'. Supported: PDF, DOCX, TXT."],
            error=f"Unsupported extension: {ext}",
            stopped_at="Parse",
            needs_review=True,
            pipeline_steps=pipeline_steps,
        )

    if os.path.getsize(path) > MAX_FILE_SIZE_BYTES:
        pipeline_steps["parse"] = "failed"
        return ParsedDocument(
            filename=filename,
            candidate_id=cid,
            file_type=ext.lstrip("."),
            status="failed",
            warnings=["File exceeds 15 MB size limit."],
            error="File too large",
            stopped_at="Parse",
            needs_review=True,
            pipeline_steps=pipeline_steps,
        )

    if ext == ".pdf":
        text, warnings, error = _parse_pdf(path)
    elif ext == ".docx":
        text, warnings, error = _parse_docx(path)
    else:
        text, warnings, error = _parse_txt(path)

    char_count = len(text)
    if error:
        pipeline_steps["parse"] = "failed"
        return ParsedDocument(
            filename=filename,
            candidate_id=cid,
            file_type=ext.lstrip("."),
            text=text,
            char_count=char_count,
            status="failed",
            warnings=warnings,
            error=error,
            stopped_at="Parse",
            needs_review=True,
            pipeline_steps=pipeline_steps,
        )

    pipeline_steps["parse"] = "done"
    status = "partial" if warnings else "success"
    return ParsedDocument(
        filename=filename,
        candidate_id=cid,
        file_type=ext.lstrip("."),
        text=text,
        char_count=char_count,
        status=status,
        warnings=warnings,
        error=None,
        stopped_at=None,
        needs_review=bool(warnings),
        pipeline_steps=pipeline_steps,
    )
