"""Core data structures for SHARINGAN's explainable screening pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

EvidenceStatus = Literal["demonstrated", "listed", "related", "not_found", "unreliable"]
MatchType = Literal["exact", "alias", "related", "none"]
ParseStatus = Literal["success", "partial", "failed"]


@dataclass
class Passage:
    """A single sentence or line extracted from a resume with its section context."""

    text: str
    section: str
    source_file: str
    line_number: int = 0


@dataclass
class ParsedDocument:
    """Result of parsing a resume file (PDF, DOCX, or TXT)."""

    filename: str
    candidate_id: str
    file_type: str
    text: str = ""
    char_count: int = 0
    status: ParseStatus = "success"
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    stopped_at: str | None = None
    needs_review: bool = False
    sections: dict[str, list[str]] = field(default_factory=dict)
    passages: list[Passage] = field(default_factory=list)
    pipeline_steps: dict[str, str] = field(default_factory=dict)


@dataclass
class JDRequirement:
    """A single structured requirement extracted from a job description."""

    req_id: str
    text: str
    category: Literal["required", "preferred", "experience", "education", "semantic"]
    source: str = "from text"
    original_category: str | None = None
    highlight_phrase: str | None = None


@dataclass
class JobDescription:
    """Structured representation of a job description preserving original text."""

    title: str
    raw_text: str
    requirements: list[JDRequirement] = field(default_factory=list)
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    required_experience_years: float | None = None
    education_requirement: str | None = None
    semantic_passages: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceEntry:
    """Traceable link between a JD requirement and supporting resume text."""

    candidate_id: str
    req_id: str
    requirement: str
    category: str
    status: EvidenceStatus
    match_type: MatchType
    evidence: str
    section: str
    source: str
    semantic_similarity: float | None = None
    credit: float = 0.0
    max_points: float = 0.0
    earned_points: float = 0.0
    warning: str | None = None
    matched_term: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScoreBreakdown:
    """Transparent 100-point relevance score breakdown."""

    required_skills: float = 0.0
    preferred_skills: float = 0.0
    semantic_relevance: float = 0.0
    experience: float = 0.0
    education: float = 0.0
    total: float = 0.0
    weights: dict[str, float] = field(
        default_factory=lambda: {
            "required_skills": 50.0,
            "preferred_skills": 10.0,
            "semantic_relevance": 25.0,
            "experience": 10.0,
            "education": 5.0,
        }
    )
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CandidateResult:
    """Complete evaluation record for one candidate."""

    candidate_id: str
    filename: str
    rank: int | None
    score: ScoreBreakdown
    evidence: list[EvidenceEntry] = field(default_factory=list)
    extraction_status: ParseStatus = "success"
    char_count: int = 0
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    stopped_at: str | None = None
    pipeline_steps: dict[str, str] = field(default_factory=dict)
    documented_experience_years: float | None = None
    education_found: list[str] = field(default_factory=list)
    extracted_skills: list[str] = field(default_factory=list)
    sections: dict[str, list[str]] = field(default_factory=dict)
    redacted_text: str = ""
    explanation_summary: str = ""
    screening_trace: list[dict[str, str]] = field(default_factory=list)
    needs_review: bool = False
    reviewed: bool = False
    review_reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "filename": self.filename,
            "rank": self.rank,
            "score": self.score.to_dict(),
            "evidence": [e.to_dict() for e in self.evidence],
            "extraction_status": self.extraction_status,
            "char_count": self.char_count,
            "warnings": self.warnings,
            "error": self.error,
            "stopped_at": self.stopped_at,
            "pipeline_steps": self.pipeline_steps,
            "documented_experience_years": self.documented_experience_years,
            "education_found": self.education_found,
            "extracted_skills": self.extracted_skills,
            "sections": self.sections,
            "explanation_summary": self.explanation_summary,
            "screening_trace": self.screening_trace,
            "needs_review": self.needs_review,
            "reviewed": self.reviewed,
            "review_reasons": self.review_reasons,
        }
