"""Skill, alias, negation, related-skill, and semantic passage matching."""

from __future__ import annotations

import re

from sharingan.embeddings import EmbeddingEngine
from sharingan.extractor import ExtractedProfile
from sharingan.models import EvidenceEntry, JobDescription, ParsedDocument, Passage

DEMONSTRATED_SECTIONS = {"experience", "internships", "projects"}
LISTED_SECTIONS = {"skills", "summary", "certifications", "other"}

NEGATION_PATTERNS = (
    r"\bno\s+(?:prior\s+)?experience\s+(?:with|in)\b",
    r"\bnot\s+familiar\s+with\b",
    r"\bno\s+knowledge\s+of\b",
    r"\bwithout\s+(?:any\s+)?experience\s+(?:with|in)\b",
    r"\bnever\s+used\b",
    r"\bnot\s+experienced\s+(?:with|in)\b",
    r"\bno\s+hands[- ]on\s+experience\s+(?:with|in)\b",
    r"\byet\s+to\s+learn\b",
    r"\bhave\s+not\s+used\b",
    r"\bhaven't\s+used\b",
    r"\black(?:s|ing)?\s+(?:experience\s+(?:with|in)\s+)?",
)


def is_negated_mention(passage_text: str, term: str) -> bool:
    """True when every clause that mentions the term negates it."""
    term_esc = re.escape(term.lower())
    mention = re.compile(r"(?<![a-z0-9_+#])" + term_esc + r"(?![a-z0-9_+#])")
    negations = [re.compile(neg + r"[^.;\n]{0,40}(?<![a-z0-9_+#])" + term_esc) for neg in NEGATION_PATTERNS]
    # "no Python experience"
    negations.append(re.compile(r"\bno\s+(?:\w+\s+){0,2}" + term_esc + r"\s+(?:experience|knowledge|exposure)"))

    clauses = re.split(r";|\.\s|\bbut\b|\bhowever\b|\balthough\b", passage_text.lower())
    mentioning = [c for c in clauses if mention.search(c)]
    return bool(mentioning) and all(any(n.search(c) for n in negations) for c in mentioning)


def _find_term_in_passage(passage_text: str, term: str) -> str | None:
    """Return exact matched substring if term appears as a standalone token, else None."""
    pattern = re.compile(r"(?<![A-Za-z0-9_+#])" + re.escape(term) + r"(?![A-Za-z0-9_+#])", re.IGNORECASE)
    match = pattern.search(passage_text)
    return match.group(0) if match else None


def _find_best_skill_evidence(
    skill: str,
    passages: list[Passage],
    skills_taxonomy: dict[str, list[str]],
    related_taxonomy: dict[str, list[str]],
    is_unreliable: bool,
) -> tuple[str, str, str, str, str | None]:
    """Search passages for exact, alias, or related evidence for a single skill.

    Returns: (status, match_type, evidence_text, section, matched_term)
    """
    aliases = skills_taxonomy.get(skill, [])
    search_terms = [skill] + [a for a in aliases if a.lower() != skill.lower()]

    demonstrated_hit: tuple[Passage, str, str] | None = None
    listed_hit: tuple[Passage, str, str] | None = None

    for passage in passages:
        for idx, term in enumerate(search_terms):
            matched = _find_term_in_passage(passage.text, term)
            if not matched:
                continue
            if is_negated_mention(passage.text, term):
                continue
            match_type = "exact" if idx == 0 else "alias"
            if passage.section in DEMONSTRATED_SECTIONS:
                demonstrated_hit = (passage, match_type, matched)
                break
            elif listed_hit is None:
                listed_hit = (passage, match_type, matched)
                break
        if demonstrated_hit is not None:
            break

    if demonstrated_hit is not None:
        p, mtype, mterm = demonstrated_hit
        status = "unreliable" if is_unreliable else "demonstrated"
        return status, mtype, p.text, p.section, mterm

    if listed_hit is not None:
        p, mtype, mterm = listed_hit
        status = "unreliable" if is_unreliable else "listed"
        return status, mtype, p.text, p.section, mterm

    # Check related skills (transferable signal only; 0 exact credit)
    related_terms = related_taxonomy.get(skill, [])
    for passage in passages:
        for rel_term in related_terms:
            matched = _find_term_in_passage(passage.text, rel_term)
            if matched and not is_negated_mention(passage.text, rel_term):
                return "related", "related", passage.text, passage.section, matched

    return "not_found", "none", "No supporting evidence found in extracted text.", "none", None


def match_candidate(
    doc: ParsedDocument,
    profile: ExtractedProfile,
    jd: JobDescription,
    skills_taxonomy: dict[str, list[str]],
    related_taxonomy: dict[str, list[str]],
    embedding_engine: EmbeddingEngine,
) -> tuple[list[EvidenceEntry], list[tuple[str, str, float]], list[str]]:
    """Match a candidate's extracted passages against all JD requirements."""
    if doc.status == "failed" or not profile.passages:
        doc.pipeline_steps["match"] = "failed"
        return [], [], []

    is_unreliable = doc.status == "partial"
    passage_texts = [p.text for p in profile.passages]

    # Compute semantic similarity between each JD semantic passage and candidate passages
    semantic_matches: list[tuple[str, str, float]] = []
    best_indices = embedding_engine.best_passage_matches(jd.semantic_passages, passage_texts)
    for jd_passage, (best_idx, sim) in zip(jd.semantic_passages, best_indices):
        matched_text = passage_texts[best_idx] if 0 <= best_idx < len(passage_texts) else ""
        semantic_matches.append((jd_passage, matched_text, sim))

    # Also compute per-skill semantic similarity to the best passage for transparency
    skill_reqs = [r for r in jd.requirements if r.category in ("required", "preferred")]
    skill_queries = [f"Experience with {r.text}" for r in skill_reqs]
    skill_sem = embedding_engine.best_passage_matches(skill_queries, passage_texts) if skill_reqs else []

    entries: list[EvidenceEntry] = []
    extracted_skills: list[str] = []

    for idx, req in enumerate(skill_reqs):
        status, match_type, ev_text, section, matched_term = _find_best_skill_evidence(
            req.text,
            profile.passages,
            skills_taxonomy,
            related_taxonomy,
            is_unreliable=is_unreliable,
        )
        if status in ("demonstrated", "listed", "unreliable"):
            extracted_skills.append(req.text)

        sem_sim = round(skill_sem[idx][1], 4) if idx < len(skill_sem) else None
        warning = "Extraction layout warning: verify passage in original file." if is_unreliable else None

        entries.append(
            EvidenceEntry(
                candidate_id=doc.candidate_id,
                req_id=req.req_id,
                requirement=req.text,
                category=req.category,
                status=status,
                match_type=match_type,
                evidence=ev_text,
                section=section,
                source=doc.filename,
                semantic_similarity=sem_sim,
                warning=warning,
                matched_term=matched_term,
            )
        )

    doc.pipeline_steps["match"] = "done"
    return entries, semantic_matches, extracted_skills
