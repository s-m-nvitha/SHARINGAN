"""PII and personal-identifier redaction to keep scoring invariant to name/contact info."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}|\b\d{10}\b)")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
LINKEDIN_GITHUB_RE = re.compile(r"(?:linkedin\.com/in/|github\.com/)\S+", re.IGNORECASE)
NAME_LINE_RE = re.compile(r"^(?:name\s*:\s*.*)$", re.IGNORECASE | re.MULTILINE)


def redact_personal_info(text: str, candidate_id: str = "CANDIDATE") -> str:
    """Remove contact details and leading name header from resume text before scoring.

    Note: Redaction is heuristic and cannot guarantee complete bias elimination;
    human review remains essential.
    """
    if not text:
        return ""

    redacted = EMAIL_RE.sub("[EMAIL]", text)
    redacted = PHONE_RE.sub("[PHONE]", redacted)
    redacted = LINKEDIN_GITHUB_RE.sub("[PROFILE_URL]", redacted)
    redacted = URL_RE.sub("[URL]", redacted)
    redacted = NAME_LINE_RE.sub(f"Name: [{candidate_id}]", redacted)

    # Mask the very first non-empty line if it looks like a standalone person name
    # (2-4 capitalized words without section keywords or punctuation)
    lines = redacted.splitlines()
    section_headers = {
        "summary",
        "experience",
        "education",
        "skills",
        "projects",
        "internships",
        "objective",
        "certifications",
    }
    for idx, line in enumerate(lines[:3]):
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower().rstrip(":")
        if lower in section_headers or any(ch.isdigit() for ch in stripped):
            break
        words = stripped.split()
        if 1 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
            lines[idx] = f"[{candidate_id}]"
            break

    return "\n".join(lines)
