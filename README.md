<div align="center">

# SHARINGAN — See Beyond the Resume

**Explainable AI-Powered Resume Screening Agent**  
*Agentic AI • Talent Intelligence • Smart Recruitment*

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![NLP](https://img.shields.io/badge/Model-all--MiniLM--L6--v2-F5A623?style=flat-square)](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
[![Runtime](https://img.shields.io/badge/Inference-PyTorch%20%2B%20ONNX%20Runtime-005CED?style=flat-square)](https://onnxruntime.ai/)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20TS-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Pytest-51%20Passed-2EA44F?style=flat-square)](tests/)
[![API](https://img.shields.io/badge/Paid%20APIs-None%20Required-8E8E98?style=flat-square)](#9-scoring-methodology-nlp-model--tradeoffs)

Built for the **Rooman Technologies — Junior AI Research Associate (24-Hour AI Agent Challenge)**<br/>
Selected Agent: **Category 1 — Resume Screening Agent (Intermediate)**

</div>

---

## 1. Project Overview

**SHARINGAN** is an explainable AI-powered resume screening agent that evaluates, ranks, and compares multiple candidates (`PDF`, `DOCX`, `TXT`) against any job description using local sentence embeddings (`sentence-transformers/all-MiniLM-L6-v2`), structured information extraction, deterministic scoring, and an inspectable **Evidence Ledger**.

> **Core Philosophy:** *SHARINGAN never just tells a recruiter who ranks first. It shows exactly how, why, and on what resume evidence that ranking was produced.*

---

## Quick Start — Run SHARINGAN in One Step

```powershell
git clone https://github.com/s-m-nvitha/SHARINGAN.git
cd SHARINGAN
.\run.bat
```

The application starts and opens automatically at **`http://127.0.0.1:8000`**.

`run.bat` automates creating the `.venv` virtual environment, installing Python dependencies from `requirements.txt`, building the React frontend bundle (if `frontend/dist/index.html` is not present), and launching the server.

- **First run:** An internet connection is required on the first run to download the `sentence-transformers/all-MiniLM-L6-v2` NLP model.
- **No paid API key is required:** Everything runs 100% locally.

---

## 2. End-to-End Architecture & Workflow

![SHARINGAN End-to-End System Workflow](docs/architecture_workflow.jpg)

### Pipeline Walkthrough
1. **Input & JD Library:** Select or create a Job Description (saved per-JD in `outputs/jd_library.json` alongside 5 built-in sample JDs) and upload 10+ `PDF`, `DOCX`, or `TXT` resumes (strictly isolated from sample data).
2. **Document Parsing (`parser.py`):** Extracts text via `PyMuPDF` and `python-docx` (including DOCX tables); flags scanned PDFs, damaged files, and multi-column layouts without crashing the batch.
3. **PII Redaction & Extraction (`redactor.py`, `extractor.py`):** Masks names, emails, phones, and URLs for name-swap invariance; segments Experience, Internships, Projects, Skills, and Education; merges overlapping date intervals; filters out unrelated non-technical roles.
4. **Local NLP Embeddings (`embeddings.py`):** Encodes JD requirements and individual resume passages into 384-d L2-normalized vectors using `all-MiniLM-L6-v2` (PyTorch primary with automatic Microsoft-signed ONNX Runtime fallback).
5. **Evidence & Semantic Matching (`matcher.py`):** Classifies each requirement as `Demonstrated`, `Listed`, `Related`, `Not found`, or `Unreliable`; enforces clause-level negation checks (`"No experience with Docker"`) and `Java` vs `JavaScript` separation.
6. **Transparent 100-Pt Scoring & Ranking (`scorer.py`, `ranking.py`):** Computes 5 weighted components (`50 / 10 / 25 / 10 / 5`); keeps failed parses unranked in the Review Center.
7. **Explainability & Evidence Ledger (`evidence.py`, `explanations.py`):** Connects every score to exact highlighted resume quotes, generates pairwise candidate comparisons, 7-petal visual evidence blooms, and candidate-vs-requirement heatmaps.
8. **Web UI & Exports (`app.py`, `exporter.py`, `evaluate.py`):** Serves the 11-screen interactive dark UI and exports `ranked.csv` and evidence-backed `ranked.json`.

---

### Interface Showcase

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screen_workspace.png" alt="SHARINGAN Workspace" width="100%"/>
      <br/><br/>
      <strong>Workspace &amp; Seven-Petal Flower</strong><br/>
      Brand hero with the 7-petal evidence flower (Required, Preferred, Experience, Education, Projects, Tools &amp; Technologies, Semantic Relevance), active JD summary, dropzone, and recent screening runs.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screen_ranking.png" alt="Candidate Ranking" width="100%"/>
      <br/><br/>
      <strong>Candidate Ranking</strong><br/>
      Ordered shortlist with candidate-specific 7-petal flowers, 100-tick segmented score bars (<code>50 / 10 / 25 / 10 / 5</code>), and human-review badges. Keyword-stuffed resumes are penalized by <code>0.7</code> listed-only credit.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screen_evidence_ledger.png" alt="Evidence Ledger" width="100%"/>
      <br/><br/>
      <strong>Evidence Ledger</strong><br/>
      Links every job requirement to the exact resume passage, section, match type (<code>exact</code>, <code>alias</code>, <code>related</code>), and point contribution — eliminating black-box scoring.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screen_score_breakdown.png" alt="Score Breakdown" width="100%"/>
      <br/><br/>
      <strong>Score Breakdown &amp; 9-Step Trace</strong><br/>
      Displays proportional component bars, exact math formulas, missing points, and a 9-step audit trace from raw input to final rank.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/screen_compare.png" alt="Candidate Comparison" width="100%"/>
      <br/><br/>
      <strong>Pairwise Candidate Comparison</strong><br/>
      Explains why Candidate A ranked above Candidate B with positive/negative component drivers and a row-by-row <code>&Delta; points</code> breakdown.
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/screen_heatmap.png" alt="Requirement Heatmap" width="100%"/>
      <br/><br/>
      <strong>Requirement Heatmap &amp; Review Center</strong><br/>
      Bird's-eye matrix of all candidates vs. requirements (clickable for supporting quotes), paired with a dedicated <strong>Review Center</strong> so scanned or damaged files are never silently rejected.
    </td>
  </tr>
</table>

---

## 3. Problem Statement & Challenge Alignment

Traditional resume screening suffers from time-consuming manual review, brittle keyword matching that misses paraphrased skills (`sklearn` vs `Scikit-learn`, `torch` vs `PyTorch`), keyword stuffing, black-box AI scores, and silent failures on scanned or damaged documents.

### Rooman Challenge Rubric Checklist

| Evaluation Category | Weight | How SHARINGAN Addresses It |
|---|---:|---|
| **Working end-to-end resume screening agent** | 30 | Parses PDF/DOCX/TXT, handles 10+ resumes in a single run, ranks with reasoning, exports CSV & JSON |
| **Approach, NLP similarity & model choice** | 25 | Passage-level `all-MiniLM-L6-v2` (384-d) + deterministic skill/alias/negation matching + TF-IDF baseline |
| **Code quality and organization** | 20 | Modular `sharingan/` package (`15` modules), typed dataclasses, `51` automated `pytest` tests across `6` test modules |
| **README clarity and reproducibility** | 15 | One-command `run.bat` / `run.sh`, `requirements.txt`, `.env.example`, sample JD & 12 resumes |
| **Tradeoff notes and reasoning** | 10 | Documented in Section 9 & [SCORING_METHODOLOGY.md](SCORING_METHODOLOGY.md) with honest limitations |

---

## 4. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Core Language** | Python 3.10+ (tested on 3.14.5) | Pipeline orchestration, extraction, scoring, CLI |
| **Document Parsing** | PyMuPDF (`pymupdf`), `python-docx` | Text extraction from PDF, DOCX paragraphs/tables, TXT |
| **NLP Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` | 384-d local sentence/passage semantic embeddings |
| **ONNX Fallback** | `onnxruntime`, `tokenizers`, `huggingface-hub` | Microsoft-signed ONNX inference when PyTorch DLLs are restricted |
| **Data & Math** | NumPy, Pandas, PyYAML | Vectorized cosine similarity, ranking tables, CSV/JSON export |
| **Web Server & UI** | Python `ThreadingHTTPServer`, React 18, Vite, TypeScript | 11-screen interactive dark UI with zero external web frameworks |
| **Testing** | Pytest | 51 automated unit & integration tests across 6 modules |

---

## 5. Repository Structure

```text
SHARINGAN/
├── sharingan/
│   ├── __init__.py
│   ├── models.py          # Shared dataclasses (ParsedDocument, EvidenceEntry, ScoreBreakdown)
│   ├── parser.py          # PDF, DOCX, TXT parsing + layout/failure diagnostics
│   ├── redactor.py        # PII / name / contact redaction
│   ├── jd_processor.py    # JD parsing preserving original text & highlight spans
│   ├── jd_library.py      # Multi-JD persistence & isolated per-JD screening runs
│   ├── extractor.py       # Section segmentation, passage splitting, date & degree extraction
│   ├── embeddings.py      # all-MiniLM-L6-v2 loader (PyTorch + ONNX fallback) & passage cache
│   ├── matcher.py         # Exact, alias, negation, related, and semantic passage matching
│   ├── scorer.py          # Centralized 100-point weighted scoring engine
│   ├── ranking.py         # Deterministic ranking + unparsed exclusion
│   ├── evidence.py        # Requirement heatmap matrix builder
│   ├── explanations.py    # Factual summaries, 9-step trace, pairwise comparison
│   ├── audit.py           # Extraction audit report
│   ├── exporter.py        # Ranked CSV and detailed JSON export
│   └── pipeline.py        # End-to-end orchestrator
├── frontend/              # React + Vite + TypeScript UI (11 screens + 7-petal flower)
├── data/
│   ├── job_description.txt
│   ├── skills.yaml
│   └── sample_resumes/    # 12 synthetic resumes (PDF, DOCX, TXT + edge cases)
├── docs/
│   ├── architecture_workflow.jpg
│   └── images/            # Live UI screenshots embedded above
├── outputs/               # Generated ranked.csv and ranked.json
├── tests/                 # 51 automated tests across 6 focused modules
│   ├── conftest.py
│   ├── test_parser.py
│   ├── test_extractor.py
│   ├── test_matching.py
│   ├── test_scoring.py
│   ├── test_ranking_and_exports.py
│   └── test_jd_library.py
├── scripts/
│   └── generate_sample_resumes.py
├── app.py                 # Web UI + REST API server
├── evaluate.py            # CLI runner + TF-IDF baseline comparison
├── run.bat / run.sh       # One-command setup & launch scripts
├── SCORING_METHODOLOGY.md # Exact formulas & worked examples
├── .env.example
└── requirements.txt
```

---

## 6. Installation & Setup

### Option 1 — One-Command Setup & Launch (Recommended)
- **Windows:** Double-click `run.bat` or run:
  ```powershell
  .\run.bat
  ```
- **macOS / Linux:**
  ```bash
  chmod +x run.sh && ./run.sh
  ```
This automatically creates `.venv`, installs `requirements.txt`, builds `frontend/dist` if missing, starts `app.py`, and opens **http://127.0.0.1:8000**.

### Option 2 — Manual Setup
1. **Clone and create a virtual environment:**
   ```bash
   git clone https://github.com/s-m-nvitha/SHARINGAN.git
   cd SHARINGAN
   python -m venv .venv
   ```
   Activate it:
   - Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Build the frontend** (requires Node.js 18+; `app.py` also attempts an automatic `npm install && npm run build` on first run if `frontend/dist` is missing):
   ```bash
   cd frontend
   npm install
   npm run build
   cd ..
   ```

4. **Optional environment configuration** (copy `.env.example` to `.env` if you want to customize):
   ```env
   SHARINGAN_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
   SHARINGAN_PORT=8000
   ```

> **First-run internet note:** On the first run, `sentence-transformers/all-MiniLM-L6-v2` weights (~90 MB) are downloaded from HuggingFace Hub and cached locally. No paid API keys are required.
>
> **Windows Application Control / Smart App Control note:** On Windows machines where Application Control blocks unsigned `torch` (`torch_cpu.dll`, `_C.pyd`) or `scikit-learn` binaries, `sharingan/embeddings.py` automatically falls back to Microsoft-signed `onnxruntime` + `tokenizers` loading the official ONNX export of `sentence-transformers/all-MiniLM-L6-v2` (`onnx/model.onnx`), and computes cosine similarities directly in NumPy—preserving identical 384-d embeddings without disabling Windows security.

---

## 7. How to Run

### Web Application (11-Screen Interactive UI)
```bash
python app.py
```
Open **http://127.0.0.1:8000** in your browser.
- **Screens:** `Workspace` (7-petal flower & upload), `JD Library` (5 sample JDs + custom JD CRUD), `Job description` (highlighted text & Required/Preferred toggle), `Resumes` (batch upload & 6-step dots), `Ranking` (candidate-specific 7-petal flowers & 100-tick bars), `Evidence ledger`, `Score breakdown` (9-step Screening Trace), `Compare`, `Heatmap`, `Review center`, and `History` (CSV/JSON downloads).

### CLI Screening & TF-IDF Baseline Comparison
```bash
python evaluate.py --jd data/job_description.txt --resumes data/sample_resumes --out outputs
```
Screens all resumes in `data/sample_resumes/`, prints the ranked table alongside a TF-IDF baseline, and writes `outputs/ranked.csv` and `outputs/ranked.json`.

### Frontend Development Mode
Run `python app.py` in one terminal and `cd frontend && npm run dev` in another, then open `http://localhost:5173` (API calls are proxied to port `8000`).

---

## 8. Sample Inputs & Verified Output

### Sample Job Description (`data/job_description.txt`)
- **Role:** Junior ML Engineer
- **Required Skills (50 pts):** `Python`, `Machine Learning`, `Scikit-learn`, `PyTorch`, `SQL`, `Git`
- **Preferred Skills (10 pts):** `FastAPI`, `Docker`, `NLP`, `MLflow`
- **Experience (10 pts):** At least 1 year of relevant ML/data/software experience
- **Education (5 pts):** Bachelor's degree in Computer Science, Data Science, AI, or a related quantitative field
- **Semantic Relevance (25 pts):** Passage-level cosine similarity across JD requirements

### Sample Output (12 Synthetic Resumes — `evaluate.py`)

| Rank | ID | Total | Required (50) | Preferred (10) | Semantic (25) | Exp (10) | Edu (5) | TF-IDF | Status |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | `C-001` | 87.17 | 50.0 | 10.0 | 12.2 | 10.0 | 5.0 | 0.2772 | `success` |
| 2 | `C-002` | 76.99 | 45.0 | 6.0 | 11.0 | 10.0 | 5.0 | 0.2160 | `success` |
| 3 | `C-008` | 75.78 | 50.0 | 2.5 | 13.3 | 10.0 | 0.0 | 0.1748 | `success` |
| 4 | `C-007` | 59.36 | 41.7 | 2.5 | 10.2 | 0.0 | 5.0 | 0.1545 | `success` (missing dates) |
| 5 | `C-003` | 58.39 | 34.2 | 0.0 | 9.2 | 10.0 | 5.0 | 0.1814 | `success` |
| 6 | `C-004` | 56.65 | 35.0 | 7.0 | 9.7 | 0.0 | 5.0 | 0.2072 | `success` (keyword-stuffed) |
| 7 | `C-006` | 51.42 | 25.8 | 0.0 | 10.6 | 10.0 | 5.0 | 0.2418 | `success` |
| 8 | `C-005` | 44.39 | 20.0 | 0.0 | 9.4 | 10.0 | 5.0 | 0.1673 | `success` (negated Docker/PyTorch) |
| 9 | `C-010` | 38.84 | 23.3 | 0.0 | 10.5 | 0.0 | 5.0 | 0.1222 | `partial` (fragmented layout) |
| 10 | `C-009` | 7.15 | 0.0 | 0.0 | 2.1 | 0.0 | 5.0 | 0.0448 | `success` (unrelated marketing) |
| - | `C-011` | 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0000 | `failed` (scanned PDF) |
| - | `C-012` | 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0000 | `failed` (corrupted DOCX) |

Notice how the **TF-IDF baseline** ranks the keyword-stuffed `C-004` (`0.2072`) above `C-008` (`0.1748`) and `C-003` (`0.1814`), whereas SHARINGAN penalizes unlisted-only skills (`0.7` credit) and missing experience (`0.0`).

---

## 9. Scoring Methodology, NLP Model & Tradeoffs

Full formulas and worked examples are documented in [SCORING_METHODOLOGY.md](SCORING_METHODOLOGY.md).

| Component | Weight | Scoring Rule |
|---|---:|---|
| **Required Skills** | 50 | Average credit (`1.0` Demonstrated in projects/work, `0.7` Listed only, `0.0` Related/Not found) |
| **Preferred Skills** | 10 | Same evidence-based credit across preferred skills |
| **Semantic Relevance** | 25 | Mean normalized passage cosine similarity: `clip((cos - 0.20) / 0.50, 0, 1) * 25` |
| **Experience** | 10 | `min(documented_relevant_years / required_years, 1) * 10` (overlapping dates merged; unrelated roles = `0`) |
| **Education** | 5 | Stated degree requirement match (supports `Bachelor's or Master's` OR-logic; never uses institution prestige) |

### NLP Model Choice, LLM Role & Tradeoffs
- **Is an LLM used?** **No external LLM or paid API key is used.** SHARINGAN pairs local `sentence-transformers/all-MiniLM-L6-v2` embeddings with deterministic Python extraction, negation checks, and transparent scoring—avoiding LLM hallucinations, external API latency, and paid credential barriers for evaluators.
- **Why `all-MiniLM-L6-v2`?** Fast, lightweight (`384-d`), runs 100% locally, and captures sentence-level semantic similarity across paraphrased project descriptions.
- **Why passage-level instead of full-resume embeddings?** `all-MiniLM-L6-v2` truncates inputs at 256 word pieces; embedding individual resume passages preserves evidence from every section and allows exact quote attribution.
- **Why not rely on embeddings alone?** Embeddings cannot reliably separate `Java` vs `JavaScript`, `Podman` vs `Docker`, or `"No experience with Docker"` vs `"Docker experience"`. Deterministic matching + negation checks handle qualification proof, while embeddings provide semantic relevance.

---

## 10. Explainability & Responsible AI

- Protected attributes (gender, age, religion, caste, photographs, institution prestige) are never scored.
- Personal identifiers (leading name header, email, phone, URLs) are redacted prior to scoring (`test_name_swap_invariance`).
- Failed/scanned/corrupted documents are **never** silently given a `0` rejection; they remain unranked and surface in the **Review Center**.
- Missing evidence does not prove lack of a skill; human review is required before any hiring decision.

---

## 11. Testing

Run the full automated test suite:

```bash
python -m pytest -v
```

All **51 tests** across `6` modular test files pass, covering ONNX/384-d embeddings, PDF/DOCX/TXT parsing, corrupted/scanned/empty files, `Java` vs `JavaScript`, clause-level negation, overlapping & unrelated experience, date formats, degree OR-logic & false-positive prevention, keyword-stuffing penalty, comparison driver explanations & ties, audit flagging, evidence grounding, CSV/JSON consistency, name-swap invariance, and multi-JD isolation.

---

## 12. Limitations & Future Improvements

- **Current limitations:** No OCR for image-only/scanned PDFs; heuristic section segmentation can be confused by complex multi-column layouts; skill credit does not measure depth/seniority; PII redaction is heuristic.
- **Keyword-stuffing tradeoff:** Listed-only skills receive reduced credit (0.7), but accumulating many listed skills can still produce a higher score than candidates with stronger documented experience. In the sample run, C-004 scores 56.65, above C-006 (51.42) and C-005 (44.39), despite receiving 0 experience points.
- **Skill vocabulary limitations:** Matching depends partly on the configured skill taxonomy and known aliases. Unrecognized terminology or substantially different descriptions may not receive full skill credit, even when the candidate has relevant experience.
- **Future improvements:** Optional local OCR (`pytesseract`) for scanned PDFs, configurable skill taxonomy editor in the UI, and optional local LLM integration for custom JD structuring with strict source-text validation.

---

## Detailed Demo Video

Watch the complete walkthrough of SHARINGAN, demonstrating the resume screening workflow, candidate ranking, explainable scoring, evidence review, and export functionality.

[▶ Watch SHARINGAN – Detailed Demo](https://youtu.be/0aB7eWsWfUY)
