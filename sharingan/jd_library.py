"""Job Description Library and per-JD screening run persistence."""

from __future__ import annotations

import datetime as dt
import json
import uuid
from pathlib import Path
from typing import Any

from sharingan.jd_processor import process_job_description
from sharingan.models import JobDescription

SAMPLE_JDS: list[dict[str, str]] = [
    {
        "id": "jd_sample_jml",
        "title": "Junior ML Engineer",
        "department": "AI / Machine Learning (Sample)",
        "raw_text": (
            "Role: Junior ML Engineer\n\n"
            "We are hiring a Junior ML Engineer to build, evaluate, and deploy practical machine learning pipelines and backend services.\n\n"
            "Required Skills:\n"
            "- Python\n- Machine Learning\n- Scikit-learn\n- PyTorch\n- SQL\n- Git\n\n"
            "Preferred Skills:\n"
            "- FastAPI\n- Docker\n- NLP\n- MLflow\n\n"
            "Experience:\n"
            "At least 1 year of relevant machine learning, data science, or software engineering experience (including internships or applied ML projects).\n\n"
            "Education:\n"
            "Bachelor's degree in Computer Science, Data Science, AI, or a related quantitative field.\n"
        ),
    },
    {
        "id": "jd_sample_pydev",
        "title": "Python Developer",
        "department": "Backend Engineering (Sample)",
        "raw_text": (
            "Role: Python Developer\n\n"
            "We are looking for a Python Developer to design reliable REST APIs, data services, and automated backend workflows.\n\n"
            "Required Skills:\n"
            "- Python\n- REST APIs\n- FastAPI\n- SQL\n- Git\n\n"
            "Preferred Skills:\n"
            "- Docker\n- Redis\n- AWS\n- CI/CD\n\n"
            "Experience:\n"
            "At least 1 year of backend Python development or internship experience.\n\n"
            "Education:\n"
            "Bachelor's degree in Computer Science or a related engineering field.\n"
        ),
    },
    {
        "id": "jd_sample_da",
        "title": "Data Analyst",
        "department": "Analytics & BI (Sample)",
        "raw_text": (
            "Role: Data Analyst\n\n"
            "We are seeking a Data Analyst to clean, analyze, and communicate actionable insights from business datasets.\n\n"
            "Required Skills:\n"
            "- Python\n- SQL\n- Pandas\n- NumPy\n- Data Preprocessing\n\n"
            "Preferred Skills:\n"
            "- Scikit-learn\n- Git\n- Machine Learning\n\n"
            "Experience:\n"
            "At least 1 year of data analysis, reporting, or applied analytics internship experience.\n\n"
            "Education:\n"
            "Bachelor's degree in Data Science, Statistics, Computer Science, or a related field.\n"
        ),
    },
    {
        "id": "jd_sample_research",
        "title": "AI/ML Research Associate",
        "department": "Applied AI Research (Sample)",
        "raw_text": (
            "Role: AI/ML Research Associate\n\n"
            "Join our research team to prototype, benchmark, and document reproducible NLP and machine learning models.\n\n"
            "Required Skills:\n"
            "- Python\n- PyTorch\n- Machine Learning\n- Deep Learning\n- NLP\n- Model Evaluation\n\n"
            "Preferred Skills:\n"
            "- Scikit-learn\n- MLflow\n- Git\n- Docker\n\n"
            "Experience:\n"
            "At least 1 year of research, internship, or applied ML experimentation experience.\n\n"
            "Education:\n"
            "Bachelor's or Master's degree in Computer Science, AI, or Machine Learning.\n"
        ),
    },
    {
        "id": "jd_sample_genai",
        "title": "Generative AI Engineer",
        "department": "LLM & Agentic Systems (Sample)",
        "raw_text": (
            "Role: Generative AI Engineer\n\n"
            "Build and evaluate retrieval-augmented generation, embedding pipelines, and production AI agent services.\n\n"
            "Required Skills:\n"
            "- Python\n- NLP\n- PyTorch\n- FastAPI\n- REST APIs\n- Git\n\n"
            "Preferred Skills:\n"
            "- Docker\n- AWS\n- MLflow\n- SQL\n\n"
            "Experience:\n"
            "At least 1 year of experience building NLP, LLM, or backend AI applications.\n\n"
            "Education:\n"
            "Bachelor's degree in Computer Science or a related technical field.\n"
        ),
    },
]


def _now_iso() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


class JDLibrary:
    """Manages multiple saved Job Descriptions and their isolated screening runs."""

    def __init__(self, storage_path: Path, skills_tax: dict[str, list[str]]) -> None:
        self.storage_path = storage_path
        self.skills_tax = skills_tax
        self.entries: dict[str, dict[str, Any]] = {}
        self.active_jd_id: str = "jd_sample_jml"
        self._load()

    def _load(self) -> None:
        if self.storage_path.exists():
            try:
                data = json.loads(self.storage_path.read_text(encoding="utf-8"))
                self.entries = data.get("entries", {})
                self.active_jd_id = data.get("active_jd_id", "jd_sample_jml")
            except Exception:
                self.entries = {}

        # Ensure sample JDs exist on first run
        if not self.entries:
            for sample in SAMPLE_JDS:
                jd = process_job_description(sample["raw_text"], self.skills_tax, title=sample["title"])
                self.entries[sample["id"]] = {
                    "id": sample["id"],
                    "title": jd.title,
                    "department": sample["department"],
                    "is_sample": True,
                    "created_at": _now_iso(),
                    "run_count": 0,
                    "last_run_at": None,
                    "job_description": jd.to_dict(),
                    "runs": [],
                }
            self.active_jd_id = SAMPLE_JDS[0]["id"]
            self.save()

        if self.active_jd_id not in self.entries and self.entries:
            self.active_jd_id = next(iter(self.entries))

    def save(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "active_jd_id": self.active_jd_id,
            "entries": self.entries,
        }
        self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def list_summaries(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for entry in self.entries.values():
            jd_dict = entry["job_description"]
            items.append(
                {
                    "id": entry["id"],
                    "title": entry["title"],
                    "department": entry.get("department", "General"),
                    "is_sample": bool(entry.get("is_sample", False)),
                    "created_at": entry.get("created_at", ""),
                    "run_count": entry.get("run_count", 0),
                    "last_run_at": entry.get("last_run_at"),
                    "required_count": len(jd_dict.get("required_skills", [])),
                    "preferred_count": len(jd_dict.get("preferred_skills", [])),
                    "raw_text": jd_dict.get("raw_text", ""),
                    "runs": [
                        {
                            "run_id": r["run_id"],
                            "timestamp": r["timestamp"],
                            "ranked_count": r["audit"]["ranked_count"],
                            "total_files": r["audit"]["total_files"],
                        }
                        for r in entry.get("runs", [])
                    ],
                }
            )
        return items

    def get_active_entry(self) -> dict[str, Any]:
        return self.entries[self.active_jd_id]

    def create_jd(self, raw_text: str, title: str | None = None, department: str = "Custom") -> dict[str, Any]:
        jd = process_job_description(raw_text, self.skills_tax, title=title or None)
        jd_id = f"jd_{uuid.uuid4().hex[:8]}"
        entry = {
            "id": jd_id,
            "title": jd.title,
            "department": department or "Custom",
            "is_sample": False,
            "created_at": _now_iso(),
            "run_count": 0,
            "last_run_at": None,
            "job_description": jd.to_dict(),
            "runs": [],
        }
        self.entries[jd_id] = entry
        self.active_jd_id = jd_id
        self.save()
        return entry

    def update_jd(
        self,
        jd_id: str,
        raw_text: str | None = None,
        title: str | None = None,
        department: str | None = None,
        jd_override: JobDescription | None = None,
    ) -> dict[str, Any]:
        if jd_id not in self.entries:
            raise KeyError(f"JD '{jd_id}' not found")
        entry = self.entries[jd_id]
        if jd_override is not None:
            entry["job_description"] = jd_override.to_dict()
            entry["title"] = jd_override.title
        elif raw_text is not None:
            jd = process_job_description(raw_text, self.skills_tax, title=title or entry["title"])
            entry["job_description"] = jd.to_dict()
            entry["title"] = jd.title
        elif title is not None:
            entry["title"] = title
            entry["job_description"]["title"] = title
        if department is not None:
            entry["department"] = department
        self.save()
        return entry

    def delete_jd(self, jd_id: str) -> None:
        if jd_id not in self.entries:
            raise KeyError(f"JD '{jd_id}' not found")
        if len(self.entries) <= 1:
            raise ValueError("Cannot delete the last remaining Job Description.")
        del self.entries[jd_id]
        if self.active_jd_id == jd_id:
            self.active_jd_id = next(iter(self.entries))
        self.save()

    def select_jd(self, jd_id: str) -> dict[str, Any]:
        if jd_id not in self.entries:
            raise KeyError(f"JD '{jd_id}' not found")
        self.active_jd_id = jd_id
        self.save()
        return self.entries[jd_id]

    def record_run(
        self,
        jd_id: str,
        candidates_data: list[dict[str, Any]],
        heatmap: dict[str, Any],
        audit: dict[str, Any],
    ) -> dict[str, Any]:
        if jd_id not in self.entries:
            raise KeyError(f"JD '{jd_id}' not found")
        entry = self.entries[jd_id]
        now = _now_iso()
        run_record = {
            "run_id": f"run_{uuid.uuid4().hex[:8]}",
            "jd_id": jd_id,
            "jd_title": entry["title"],
            "timestamp": now,
            "candidates": candidates_data,
            "heatmap": heatmap,
            "audit": audit,
        }
        entry.setdefault("runs", []).insert(0, run_record)
        entry["runs"] = entry["runs"][:10]  # keep latest 10 runs per JD
        entry["run_count"] = entry.get("run_count", 0) + 1
        entry["last_run_at"] = now
        self.save()
        return run_record
