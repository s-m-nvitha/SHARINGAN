"""Generate 12 synthetic resumes (PDF, DOCX, TXT) for the Junior ML Engineer role."""

from __future__ import annotations

from pathlib import Path
import docx
import fitz

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_resumes"


def _write_pdf(path: Path, lines: list[str]) -> None:
    doc = fitz.open()
    page = doc.new_page()
    y = 50
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 16
        if y > 770:
            page = doc.new_page()
            y = 50
    doc.save(str(path))
    doc.close()


def _write_docx(path: Path, paragraphs: list[str], table_rows: list[list[str]] | None = None) -> None:
    document = docx.Document()
    for p in paragraphs:
        document.add_paragraph(p)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    document.save(str(path))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Strong match (PDF) - C-001
    _write_pdf(
        OUT_DIR / "resume_C-001.pdf",
        [
            "Aarav Sharma",
            "aarav.sharma@example.com | +91-9876543210",
            "SUMMARY",
            "Junior ML Engineer with hands-on experience building supervised learning pipelines and APIs.",
            "EXPERIENCE",
            "ML Engineer Intern, QuantAI Labs (Jan 2025 - Mar 2026)",
            "- Built customer churn and fraud detection models in Python using Scikit-learn and PyTorch.",
            "- Deployed inference endpoints with FastAPI and Docker containers.",
            "- Wrote SQL queries on PostgreSQL feature stores and tracked experiments in MLflow.",
            "- Collaborated using Git and GitHub Actions CI/CD.",
            "PROJECTS",
            "- Developed a sentence-transformer NLP document classifier.",
            "EDUCATION",
            "B.Tech in Computer Science and Engineering, 2024",
        ],
    )

    # 2. Strong match with paraphrased skills (DOCX) - C-002
    _write_docx(
        OUT_DIR / "resume_C-002.docx",
        [
            "Priya Nair",
            "priya.nair@example.com",
            "EXPERIENCE",
            "Junior Data Scientist, FinPulse (Jun 2024 - Aug 2025)",
            "Implemented supervised learning models with sklearn and neural networks in torch.",
            "Built PostgreSQL data pipelines and automated model evaluation with cross-validation.",
            "PROJECTS",
            "Natural language processing ticket router using Hugging Face transformers.",
            "SKILLS",
            "Python, Git, FastAPI, MLflow",
            "EDUCATION",
            "Bachelor of Engineering in Artificial Intelligence and Data Science",
        ],
    )

    # 3. Partial match + related Podman for Docker (PDF) - C-003
    _write_pdf(
        OUT_DIR / "resume_C-003.pdf",
        [
            "Rohan Verma",
            "rohan.verma@example.com",
            "EXPERIENCE",
            "Software Intern, CloudGrid (Jan 2025 - Dec 2025)",
            "- Built Python data cleaning scripts and trained Scikit-learn classifiers.",
            "- Containerised staging services with Podman.",
            "SKILLS",
            "Python, SQL, Git, PyTorch",
            "EDUCATION",
            "B.Sc in Computer Science",
        ],
    )

    # 4. Keyword-stuffed resume (TXT) - C-004 (listed only, no demonstration)
    (OUT_DIR / "resume_C-004.txt").write_text(
        """Vikram Singh
vikram.singh@example.com
SUMMARY
Passionate fresher looking for opportunities.
SKILLS
Python, Machine Learning, Scikit-learn, PyTorch, SQL, Git, FastAPI, Docker, NLP, MLflow, AWS, Redis
EDUCATION
B.Tech in Information Technology
""",
        encoding="utf-8",
    )

    # 5. Negated skills + Java vs JavaScript distinction (TXT) - C-005
    (OUT_DIR / "resume_C-005.txt").write_text(
        """Meera Iyer
EXPERIENCE
Backend Developer Intern, WebCraft (Mar 2024 - Mar 2025)
- Built web frontends using JavaScript and Node.js.
- Wrote SQL queries for reporting dashboards.
- Note: No experience with Docker or PyTorch yet.
SKILLS
JavaScript, SQL, Git, Python
EDUCATION
B.E. in Computer Science
""",
        encoding="utf-8",
    )

    # 6. Related non-equivalent skills (TensorFlow instead of PyTorch, Flask instead of FastAPI) (DOCX) - C-006
    _write_docx(
        OUT_DIR / "resume_C-006.docx",
        [
            "Ananya Rao",
            "EXPERIENCE",
            "ML Intern, VisionWorks (Jul 2024 - Jul 2025)",
            "Trained image classifiers using TensorFlow and Keras.",
            "Served predictions via Flask REST APIs.",
            "SKILLS",
            "Python, Machine Learning, SQL, Git",
            "EDUCATION",
            "Bachelor's degree in Data Science",
        ],
    )

    # 7. Missing employment dates (TXT) - C-007
    (OUT_DIR / "resume_C-007.txt").write_text(
        """Karthik Menon
EXPERIENCE
Data Analyst, RetailMetrics
- Built Python ETL jobs and Scikit-learn regression models.
- Queried SQL databases and tracked code with Git.
PROJECTS
- Sentiment analysis NLP notebook using PyTorch.
EDUCATION
B.Tech in Computer Science
""",
        encoding="utf-8",
    )

    # 8. Missing education section (DOCX with table) - C-008
    _write_docx(
        OUT_DIR / "resume_C-008.docx",
        [
            "Sneha Kulkarni",
            "EXPERIENCE",
            "Junior ML Developer, ByteWave (Jan 2024 - Jun 2025)",
            "Developed Python ML pipelines with Scikit-learn and PyTorch.",
        ],
        table_rows=[
            ["Skill", "Context"],
            ["SQL & Git", "Daily production workflow"],
            ["FastAPI", "Model serving API"],
        ],
    )

    # 9. Weak match (unrelated marketing background) (TXT) - C-009
    (OUT_DIR / "resume_C-009.txt").write_text(
        """Arjun Mehta
EXPERIENCE
Digital Marketing Executive, BrandSpark (Jan 2023 - Dec 2024)
- Managed social media campaigns, SEO content, and Google Analytics reporting.
- Coordinated with design teams for product launches.
EDUCATION
Bachelor of Business Administration
""",
        encoding="utf-8",
    )

    # 10. Multi-column / fragmented PDF layout warning (PDF) - C-010
    _write_pdf(
        OUT_DIR / "resume_C-010.pdf",
        [
            "Neha",
            "Gupta",
            "Skills",
            "Python",
            "SQL",
            "Git",
            "ML",
            "Experience",
            "Intern",
            "2024",
            "Built",
            "models",
            "Education",
            "B.Tech",
            "CS",
        ],
    )

    # 11. Scanned / image-only PDF (no selectable text) - C-011
    doc = fitz.open()
    doc.new_page()  # blank page with 0 text characters
    doc.save(str(OUT_DIR / "resume_C-011.pdf"))
    doc.close()

    # 12. Corrupted DOCX file - C-012
    (OUT_DIR / "resume_C-012.docx").write_bytes(b"NOT_A_VALID_DOCX_ZIP_ARCHIVE_CORRUPTED")

    print(f"Generated 12 synthetic resumes in {OUT_DIR}")


if __name__ == "__main__":
    main()
