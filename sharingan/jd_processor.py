"""Job description processor: extracts structured requirements while preserving original text."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from sharingan.models import JDRequirement, JobDescription


def load_skills_taxonomy(skills_path: str | Path) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Load canonical skills + aliases and related skill mappings from YAML."""
    path = Path(skills_path)
    if not path.exists():
        return {}, {}
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    skills = data.get("skills", {}) or {}
    related = data.get("related_skills", {}) or {}
    return skills, related


def _find_skills_in_text(text: str, taxonomy: dict[str, list[str]]) -> list[tuple[str, str]]:
    """Return list of (canonical_skill, matched_phrase) found in text, preserving order."""
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    lower = text.lower()

    # Check longer aliases first to avoid partial collisions (e.g., JavaScript before Java)
    alias_pairs: list[tuple[str, str]] = []
    for canonical, aliases in taxonomy.items():
        for alias in [canonical, *aliases]:
            alias_pairs.append((canonical, alias))
    alias_pairs.sort(key=lambda pair: len(pair[1]), reverse=True)

    # Track matched character spans so "javascript" doesn't also trigger "java"
    occupied_spans: list[tuple[int, int]] = []

    for canonical, alias in alias_pairs:
        if canonical in seen:
            continue
        pattern = re.compile(r"(?<![A-Za-z0-9_+#])" + re.escape(alias.lower()) + r"(?![A-Za-z0-9_+#])")
        for m in pattern.finditer(lower):
            span = (m.start(), m.end())
            if any(not (span[1] <= s[0] or span[0] >= s[1]) for s in occupied_spans):
                continue
            occupied_spans.append(span)
            seen.add(canonical)
            found.append((canonical, text[m.start() : m.end()]))
            break

    return found


def _extract_experience_years(text: str) -> tuple[float | None, str | None]:
    """Extract minimum required years of experience if explicitly stated."""
    patterns = [
        r"(?:at\s+least|minimum(?:\s+of)?|min\.?)\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)",
        r"(\d+(?:\.\d+)?)\+\s*(?:years?|yrs?)\s+(?:of\s+)?(?:relevant\s+)?experience",
        r"(\d+(?:\.\d+)?)\s*(?:-\s*\d+(?:\.\d+)?)?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:relevant\s+)?(?:experience|ml|backend|software)",
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            return float(match.group(1)), match.group(0)
    return None, None


def _extract_education_requirement(text: str) -> tuple[str | None, str | None]:
    """Extract stated degree requirement if present."""
    patterns = [
        r"(?:bachelor(?:'s)?|b\.?tech|b\.?e\.?|b\.?s\.?|master(?:'s)?|m\.?s\.?|m\.?tech|ph\.?d\.?)\s+(?:degree\s+)?(?:in\s+[^\n.;]+)?",
    ]
    for pat in patterns:
        match = re.search(pat, text, re.IGNORECASE)
        if match:
            phrase = match.group(0).strip().rstrip(".")
            return phrase, phrase
    return None, None


def process_job_description(
    raw_text: str,
    skills_taxonomy: dict[str, list[str]],
    title: str | None = None,
) -> JobDescription:
    """Parse a job description into required/preferred skills, experience, education, and semantic passages."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    detected_title = title or "Target Role"
    if not title:
        for ln in lines[:3]:
            if ln.lower().startswith("role:"):
                detected_title = ln.split(":", 1)[1].strip()
                break
            if len(ln.split()) <= 6 and not ln.endswith("."):
                detected_title = ln
                break

    # Split text into required vs preferred sections when headings exist
    req_lines: list[str] = []
    pref_lines: list[str] = []
    mode = "required"
    for ln in lines:
        low = ln.lower()
        if any(tok in low for tok in ("preferred", "good to have", "nice to have", "bonus")):
            mode = "preferred"
        elif any(tok in low for tok in ("required", "must have", "requirements", "qualifications")):
            mode = "required"
        elif low.startswith(("experience:", "education:")):
            mode = "meta"
        if mode == "preferred":
            pref_lines.append(ln)
        elif mode == "required":
            req_lines.append(ln)

    req_block = "\n".join(req_lines) if req_lines else raw_text
    pref_block = "\n".join(pref_lines)

    req_skills_found = _find_skills_in_text(req_block, skills_taxonomy)
    pref_skills_found = [
        (c, p) for (c, p) in _find_skills_in_text(pref_block, skills_taxonomy)
        if c not in {r[0] for r in req_skills_found}
    ]

    # Fallback: if no skills found in split blocks, scan whole JD as required
    if not req_skills_found and not pref_skills_found:
        req_skills_found = _find_skills_in_text(raw_text, skills_taxonomy)

    exp_years, exp_phrase = _extract_experience_years(raw_text)
    edu_req, edu_phrase = _extract_education_requirement(raw_text)

    requirements: list[JDRequirement] = []
    for idx, (skill, phrase) in enumerate(req_skills_found, start=1):
        requirements.append(
            JDRequirement(
                req_id=f"R{idx}",
                text=skill,
                category="required",
                source="from text",
                highlight_phrase=phrase,
            )
        )
    for idx, (skill, phrase) in enumerate(pref_skills_found, start=1):
        requirements.append(
            JDRequirement(
                req_id=f"P{idx}",
                text=skill,
                category="preferred",
                source="from text",
                highlight_phrase=phrase,
            )
        )
    if exp_years is not None:
        requirements.append(
            JDRequirement(
                req_id="E1",
                text=f"{exp_years:g}+ years relevant experience",
                category="experience",
                source="from text",
                highlight_phrase=exp_phrase,
            )
        )
    if edu_req:
        requirements.append(
            JDRequirement(
                req_id="D1",
                text=edu_req,
                category="education",
                source="from text",
                highlight_phrase=edu_phrase,
            )
        )

    # Semantic passages: keep meaningful requirements & short skills, skip bare section headings
    heading_tokens = {
        "required skills",
        "preferred skills",
        "good to have",
        "nice to have",
        "requirements",
        "qualifications",
        "experience",
        "education",
    }
    semantic_passages: list[str] = []
    cur_section = "requirement"
    for ln in lines:
        low = ln.lower().rstrip(":").strip()
        if ln.lower().startswith("role:"):
            continue
        if low in heading_tokens:
            cur_section = low
            continue
        cleaned = ln.lstrip("-•* ").strip()
        if not cleaned:
            continue
        if len(cleaned.split()) <= 3:
            semantic_passages.append(f"{cur_section}: {cleaned}")
        else:
            semantic_passages.append(cleaned)
    if not semantic_passages:
        semantic_passages = [raw_text.strip()]

    requirements.append(
        JDRequirement(
            req_id="S1",
            text="Whole description vs resume passages",
            category="semantic",
            source="no keywords",
        )
    )

    return JobDescription(
        title=detected_title,
        raw_text=raw_text,
        requirements=requirements,
        required_skills=[s for s, _ in req_skills_found],
        preferred_skills=[s for s, _ in pref_skills_found],
        required_experience_years=exp_years,
        education_requirement=edu_req,
        semantic_passages=semantic_passages,
    )
