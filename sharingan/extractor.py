"""Structured resume extraction: sections, passages, experience durations, and education."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from sharingan.models import ParsedDocument, Passage

SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "experience": (
        "work experience",
        "professional experience",
        "experience",
        "employment",
        "work history",
    ),
    "internships": ("internships", "internship", "internship experience"),
    "projects": ("projects", "academic projects", "key projects", "personal projects"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tools"),
    "education": ("education", "academic background", "qualifications", "academic qualifications"),
    "summary": ("summary", "profile", "objective", "about me", "career objective"),
    "certifications": ("certifications", "certificates", "courses", "awards"),
}

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

DATE_RANGE_RE = re.compile(
    r"(?P<m1>[A-Za-z]{3,9})?\s*(?P<y1>20\d{2}|19\d{2})\s*(?:-|–|—|to)\s*"
    r"(?P<present>present|current|now|till\s*date|ongoing|(?P<m2>[A-Za-z]{3,9})?\s*(?P<y2>20\d{2}|19\d{2}))",
    re.IGNORECASE,
)

EXPLICIT_DURATION_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(years?|yrs?|months?|mos?)\s+(?:of\s+)?(?:experience|internship|work)?",
    re.IGNORECASE,
)

DEGREE_LINE_RE = re.compile(
    r"\b(bachelor(?:'s)?|b\.?\s*tech|b\.?\s*e\.?|b\.?\s*sc\.?|b\.?\s*s\.?|"
    r"master(?:'s)?|m\.?\s*tech|m\.?\s*e\.?|m\.?\s*sc\.?|m\.?\s*s\.?|m\.?\s*c\.?\s*a\.?|ph\.?\s*d\.?)\b",
    re.IGNORECASE,
)


@dataclass
class ExtractedProfile:
    """Structured information extracted from a parsed & redacted resume."""

    sections: dict[str, list[str]] = field(default_factory=dict)
    passages: list[Passage] = field(default_factory=list)
    documented_experience_years: float | None = None
    education_found: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _match_section_header(line: str) -> str | None:
    """Return canonical section name if line is a section header, else None."""
    cleaned = line.strip().rstrip(":").strip().lower()
    if len(cleaned) > 40 or not cleaned:
        return None
    for canonical, aliases in SECTION_ALIASES.items():
        if cleaned in aliases:
            return canonical
    return None


def segment_sections(text: str) -> dict[str, list[str]]:
    """Split resume text into canonical sections while preserving line order."""
    sections: dict[str, list[str]] = {}
    current = "summary"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        header = _match_section_header(line)
        if header:
            current = header
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def build_passages(sections: dict[str, list[str]], source_file: str) -> list[Passage]:
    """Convert sectioned lines into sentence/clause passages for evidence & embeddings."""
    passages: list[Passage] = []
    line_no = 0
    for section, lines in sections.items():
        for line in lines:
            line_no += 1
            cleaned = line.lstrip("-•* ").strip()
            if not cleaned:
                continue
            # Split long multi-sentence lines into individual sentences for sharper evidence
            parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", cleaned)
            for part in parts:
                p = part.strip()
                if p:
                    passages.append(
                        Passage(
                            text=p,
                            section=section,
                            source_file=source_file,
                            line_number=line_no,
                        )
                    )
    return passages


def extract_experience_years(sections: dict[str, list[str]]) -> tuple[float | None, list[str]]:
    """Calculate documented relevant experience years from date ranges or explicit durations.

    Never invents missing dates. Returns (years_or_None, warnings).
    """
    warnings: list[str] = []
    exp_lines = sections.get("experience", []) + sections.get("internships", [])
    if not exp_lines:
        return None, warnings

    today = dt.date.today()
    total_months = 0.0
    found_any_date = False

    for line in exp_lines:
        for m in DATE_RANGE_RE.finditer(line):
            found_any_date = True
            y1 = int(m.group("y1"))
            m1_str = (m.group("m1") or "jan").lower()
            m1 = MONTH_MAP.get(m1_str, 1)
            start = dt.date(y1, m1, 1)

            present_val = (m.group("present") or "").lower()
            if any(tok in present_val for tok in ("present", "current", "now", "till", "ongoing")):
                end = today
            else:
                y2 = int(m.group("y2"))
                m2_str = (m.group("m2") or "dec").lower()
                m2 = MONTH_MAP.get(m2_str, 12)
                end = dt.date(y2, m2, 28)

            if end >= start:
                months = (end.year - start.year) * 12 + (end.month - start.month) + 1
                total_months += max(1, min(months, 240))

    if not found_any_date:
        # Check explicit durations like "6 months internship" or "1.5 years experience"
        exp_text = "\n".join(exp_lines + sections.get("summary", []))
        for m in EXPLICIT_DURATION_RE.finditer(exp_text):
            val = float(m.group(1))
            unit = m.group(2).lower()
            if unit.startswith("m"):
                total_months += val
            else:
                total_months += val * 12.0
            found_any_date = True

    if not found_any_date:
        warnings.append("Experience section found, but employment dates or durations are missing.")
        return None, warnings

    return round(total_months / 12.0, 2), warnings


def extract_education(sections: dict[str, list[str]], full_text: str) -> tuple[list[str], list[str]]:
    """Extract stated education entries without using institution prestige."""
    warnings: list[str] = []
    edu_lines = sections.get("education", [])
    found: list[str] = []

    search_lines = edu_lines if edu_lines else full_text.splitlines()
    for line in search_lines:
        clean = line.strip().lstrip("-•* ").strip()
        if DEGREE_LINE_RE.search(clean):
            found.append(clean)

    if not found:
        warnings.append("No formal education degree statement found in extracted text.")
    return found, warnings


def extract_profile(doc: ParsedDocument, redacted_text: str) -> ExtractedProfile:
    """Run structured extraction on a parsed, redacted resume."""
    if doc.status == "failed" or not redacted_text.strip():
        doc.pipeline_steps["extract"] = "failed"
        return ExtractedProfile(warnings=list(doc.warnings))

    sections = segment_sections(redacted_text)
    passages = build_passages(sections, doc.filename)
    exp_years, exp_warnings = extract_experience_years(sections)
    edu_found, edu_warnings = extract_education(sections, redacted_text)

    warnings = list(doc.warnings) + exp_warnings + edu_warnings
    doc.sections = sections
    doc.passages = passages
    doc.pipeline_steps["extract"] = "done"

    return ExtractedProfile(
        sections=sections,
        passages=passages,
        documented_experience_years=exp_years,
        education_found=edu_found,
        warnings=warnings,
    )
