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

_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
)
_YEAR = r"(?:(?:19|20)\d{2}|['’]\d{2})"
_DASH = r"\s*(?:-|–|—|\bto\b)\s*"

# Accepts "Jan 2024", "Aug. 2024", "Jan '24", "01/2024", "2024" and "Jan - Jun 2024".
DATE_RANGE_RE = re.compile(
    rf"(?:\b(?P<m1>{_MONTH})\s*|\b(?P<n1>0?[1-9]|1[0-2])/)?(?P<y1>{_YEAR})?"
    rf"{_DASH}"
    rf"(?P<present>present|current|now|till\s*date|ongoing|"
    rf"(?:\b(?P<m2>{_MONTH})\s*|\b(?P<n2>0?[1-9]|1[0-2])/)?(?P<y2>{_YEAR}))",
    re.IGNORECASE,
)


def _year(token: str) -> int:
    return 2000 + int(token[1:]) if token[0] in "'’" else int(token)


def _month(name: str | None, number: str | None, default: int) -> int:
    if number:
        return int(number)
    if name:
        return MONTH_MAP.get(name.lower().rstrip("."), default)
    return default


def _date_ranges(line: str) -> list[re.Match]:
    """Matches with a usable start: a year, or a month that borrows the end year."""
    out = []
    for m in DATE_RANGE_RE.finditer(line):
        if m.group("y1") or ((m.group("m1") or m.group("n1")) and m.group("y2")):
            out.append(m)
    return out


EXPLICIT_DURATION_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(years?|yrs?|months?|mos?)\s+(?:of\s+)?(?:experience|internship|work)?",
    re.IGNORECASE,
)

DEGREE_LINE_RE = re.compile(
    r"(?i:\b(?:bachelor(?:'s)?|master(?:'s)?|b\.?\s*tech|m\.?\s*tech|b\.?\s*sc|m\.?\s*sc|m\.?\s*c\.?\s*a|ph\.?\s*d)\b)"
    r"|(?i:\b(?:b\.\s*e|b\.\s*s|m\.\s*e|m\.\s*s)\.)"
    r"|\b(?:B\.E|B\.S|M\.E|M\.S)\b"
    # Undotted BE/BS/MS/ME only when capitalised and followed by degree punctuation, "in <Field>", or a specialization
    r"|\b(?:BE|BS|MS|ME)\b(?=\s*(?:\(|[-,]|\s+in\s+[A-Z]|\s+(?:CSE|AI|IT|ECE|CS|DS|Computer|Data|Artificial|Machine|Math|Engineering|Science)\b))",
)

TECH_RELEVANCE_TOKENS = {
    "python", "ml", "machine learning", "deep learning", "data science", "data scientist",
    "data engineer", "data analyst", "software engineer", "software developer", "backend",
    "developer", "pytorch", "tensorflow", "scikit-learn", "sklearn", "sql", "postgresql",
    "fastapi", "flask", "docker", "nlp", "llm", "etl", "built models", "trained models",
    "predictive model", "model training",
}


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


def _merge_month_intervals(intervals: list[tuple[int, int]]) -> int:
    """Merge overlapping [start_ym, end_ym] month intervals and return unique months."""
    if not intervals:
        return 0
    sorted_iv = sorted(intervals)
    merged: list[tuple[int, int]] = [sorted_iv[0]]
    for start, end in sorted_iv[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e + 1:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return sum((e - s + 1) for s, e in merged)


def _is_relevant_experience_block(block_lines: list[str], jd_skills: set[str] | None = None) -> bool:
    """Check whether an experience block has technical/domain relevance to the target role."""
    joined = " ".join(block_lines).lower()
    if jd_skills:
        for skill in jd_skills:
            if re.search(r"(?<![A-Za-z0-9_+#])" + re.escape(skill.lower()) + r"(?![A-Za-z0-9_+#])", joined):
                return True
    return any(re.search(r"\b" + re.escape(tok) + r"\b", joined) for tok in TECH_RELEVANCE_TOKENS)


def extract_experience_years(
    sections: dict[str, list[str]],
    jd_skills: set[str] | None = None,
) -> tuple[float | None, list[str]]:
    """Calculate documented relevant experience years, merging overlapping date ranges.

    Never invents missing dates and filters out clearly unrelated non-technical roles.
    """
    warnings: list[str] = []
    exp_lines = sections.get("experience", []) + sections.get("internships", [])
    if not exp_lines:
        return None, warnings

    today = dt.date.today()
    today_ym = today.year * 12 + (today.month - 1)
    intervals: list[tuple[int, int]] = []
    explicit_months = 0.0
    found_any_date = False
    relevant_found = False

    # Group lines by role/date header so each role's relevance is checked with its bullets
    blocks: list[list[str]] = []
    for line in exp_lines:
        if not blocks:
            blocks.append([line])
        elif _date_ranges(line):
            previous = blocks[-1]
            title_above = (
                len(previous) > 1
                and not previous[-1].startswith(("-", "•", "*"))
                and not previous[-1].endswith(".")
                and not line.startswith(("-", "•", "*"))
            )
            blocks.append([previous.pop(), line] if title_above else [line])
        else:
            blocks[-1].append(line)

    for block in blocks:
        block_has_date = False
        is_rel = _is_relevant_experience_block(block, jd_skills)
        for line in block:
            for m in _date_ranges(line):
                found_any_date = True
                block_has_date = True
                if not is_rel:
                    continue
                relevant_found = True
                y2 = _year(m.group("y2")) if m.group("y2") else None
                y1 = _year(m.group("y1")) if m.group("y1") else y2
                start_ym = y1 * 12 + (_month(m.group("m1"), m.group("n1"), 1) - 1)

                if y2 is None:
                    end_ym = today_ym
                else:
                    end_ym = y2 * 12 + (_month(m.group("m2"), m.group("n2"), 12) - 1)
                    end_ym = min(end_ym, today_ym)

                if end_ym >= start_ym:
                    end_ym = min(end_ym, start_ym + 240)
                    intervals.append((start_ym, end_ym))

        if not block_has_date and is_rel:
            for m in EXPLICIT_DURATION_RE.finditer(" ".join(block)):
                found_any_date = True
                relevant_found = True
                val = float(m.group(1))
                unit = m.group(2).lower()
                explicit_months += val if unit.startswith("m") else val * 12.0

    if not found_any_date:
        exp_text = "\n".join(exp_lines + sections.get("summary", []))
        if _is_relevant_experience_block([exp_text], jd_skills):
            for m in EXPLICIT_DURATION_RE.finditer(exp_text):
                val = float(m.group(1))
                unit = m.group(2).lower()
                explicit_months += val if unit.startswith("m") else val * 12.0
                found_any_date = True
                relevant_found = True

    if not found_any_date:
        warnings.append("Experience section found, but employment dates or durations are missing.")
        return None, warnings

    if not relevant_found:
        warnings.append("Documented experience appears unrelated to the target technical requirements.")
        return 0.0, warnings

    total_months = _merge_month_intervals(intervals) + explicit_months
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


def extract_profile(
    doc: ParsedDocument,
    redacted_text: str,
    jd_skills: set[str] | None = None,
) -> ExtractedProfile:
    """Run structured extraction on a parsed, redacted resume."""
    if doc.status == "failed" or not redacted_text.strip():
        doc.pipeline_steps["extract"] = "failed"
        return ExtractedProfile(warnings=list(doc.warnings))

    sections = segment_sections(redacted_text)
    passages = build_passages(sections, doc.filename)
    exp_years, exp_warnings = extract_experience_years(sections, jd_skills=jd_skills)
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
