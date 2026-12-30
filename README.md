# SHARINGAN — See Beyond the Resume

**Explainable AI-Powered Resume Screening Agent**  
*Agentic AI • Talent Intelligence • Smart Recruitment*  
Developed for the **Rooman Technologies — Junior AI Research Associate, 24-Hour AI Agent Challenge**.

---

## 1. Project Overview

SHARINGAN is an explainable AI-powered resume screening agent that evaluates, ranks, and compares candidates against a job description using local sentence embeddings (`sentence-transformers/all-MiniLM-L6-v2`), structured information extraction, deterministic scoring, and an inspectable **Evidence Ledger**.

**Core philosophy:** *SHARINGAN never just tells a recruiter who ranks first. It shows exactly how, why, and on what evidence that ranking was produced.*

---

## 2. Problem Statement

Traditional resume screening suffers from:
- Time-consuming manual review across large applicant pools.
- Brittle keyword matching that misses paraphrased skills (`sklearn` vs `Scikit-learn`, `torch` vs `PyTorch`).
- Keyword stuffing that inflates scores without real project/work demonstration.
- Black-box AI scores with no supporting excerpts.
- Silent failures on scanned PDFs, damaged DOCX files, or multi-column layouts.

---

## 3. Key Features

- **Multi-format parsing (`PDF`, `DOCX`, `TXT`)** via PyMuPDF and `python-docx` (including DOCX tables), with layout and failure diagnostics.
- **Evidence Ledger:** Links every job requirement to the exact supporting resume excerpt, section, match type, and point contribution.
- **Demonstrated vs. Listed Distinction:** Credits skills demonstrated in `Experience` / `Internships` / `Projects` (`1.0`) higher than skills merely listed in a `Skills` section (`0.7`), reducing keyword stuffing.
- **Negation & Token-Boundary Awareness:** Ignores negated mentions (e.g., `"No experience with Docker"`) and strictly separates `Java` from `JavaScript`.
- **Related Signal Tracking:** Surfaces transferable skills (e.g., `Podman` for `Docker`, `TensorFlow` for `PyTorch`) as `Related` (`0` exact credit) for human review.
- **PII Redaction:** Strips emails, phone numbers, URLs, and leading name headers before scoring (`name-swap invariant`).
- **10-Screen Editorial Web UI:** Workspace with 100-filament radial evidence bloom, JD analysis with inline phrase highlights, pipeline-step Resume Processing, Candidate Ranking with 100-tick bars, Evidence Ledger, Score Breakdown with 9-step Screening Trace, Pairwise Compare, Requirement Heatmap, Review Center, and CSV/JSON Export.

---

## 4. Technology Stack

- **Core:** Python 3.11+ (tested on Python 3.14.5), NumPy, Pandas, PyYAML, Pytest
- **Document Parsing:** PyMuPDF (`pymupdf`), `python-docx`
- **NLP Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (PyTorch primary with automatic ONNX Runtime fallback for environments where PyTorch DLLs are restricted)
- **Web UI & Server:** React 18 + Vite + TypeScript served by Python's built-in `http.server` (`app.py`) — zero external web frameworks or paid API keys required.

---

## 5. Architecture

```text
SHARINGAN/
├── sharingan/
│   ├── __init__.py
│   ├── models.py        # Shared dataclasses (ParsedDocument, EvidenceEntry, ScoreBreakdown, etc.)
│   ├── parser.py        # PDF, DOCX, TXT parsing + layout/failure diagnostics
│   ├── redactor.py      # PII / name / contact redaction
│   ├── jd_processor.py  # JD parsing preserving original text & highlight spans
│   ├── extractor.py     # Section segmentation, passage splitting, date & degree extraction
│   ├── embeddings.py    # all-MiniLM-L6-v2 loader (PyTorch + ONNX fallback) & passage cache
│   ├── matcher.py       # Exact, alias, negation, related, and semantic passage matching
│   ├── scorer.py        # Centralized 100-point weighted scoring engine
│   ├── ranking.py       # Deterministic ranking + unparsed exclusion
│   ├── evidence.py      # Requirement heatmap matrix builder
│   ├── explanations.py  # Factual summaries, 9-step trace, pairwise comparison
│   ├── audit.py         # Extraction audit report
│   ├── exporter.py      # Ranked CSV and detailed JSON export
│   └── pipeline.py      # End-to-end orchestrator
├── frontend/            # React + Vite + TypeScript UI (10 screens)
├── data/
│   ├── job_description.txt
│   ├── skills.yaml
│   └── sample_resumes/  # 12 synthetic resumes (PDF, DOCX, TXT + edge cases)
├── outputs/             # Generated ranked.csv and ranked.json
├── tests/
│   └── test_sharingan.py
├── scripts/
│   └── generate_sample_resumes.py
├── app.py               # Web UI + REST API server
├── evaluate.py          # CLI runner + TF-IDF baseline comparison
├── SCORING_METHODOLOGY.md
└── requirements.txt
```

---

## 6. Installation

1. **Clone the repository and create a virtual environment:**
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

> **First-run internet note:** On the first run, `sentence-transformers/all-MiniLM-L6-v2` weights (~90 MB) are downloaded from HuggingFace Hub and cached locally. No paid API keys are required.
>
> **Windows Application Control / Smart App Control note:** On Windows machines where Application Control blocks unsigned `torch` (`torch_cpu.dll`, `_C.pyd`) or `scikit-learn` binaries, `sharingan/embeddings.py` automatically falls back to Microsoft-signed `onnxruntime` + `tokenizers` loading the official ONNX export of `sentence-transformers/all-MiniLM-L6-v2` (`onnx/model.onnx`), and computes cosine similarities directly in NumPy—preserving identical 384-d embeddings without disabling Windows security.

---

## 7. How to Run

### One-Command Setup & Launch
- **Windows:** Double-click `run.bat` or run `.\run.bat`
- **macOS / Linux:** `chmod +x run.sh && ./run.sh`

This automatically creates `.venv`, installs `requirements.txt`, builds `frontend/dist` if missing, starts `app.py`, and opens `http://127.0.0.1:8000`.

### Option A — Interactive Web Application
```bash
python app.py
```
Open `http://127.0.0.1:8000` in your browser.

### Option B — CLI Screening & TF-IDF Baseline Comparison
```bash
python evaluate.py --jd data/job_description.txt --resumes data/sample_resumes --out outputs
```
This screens all resumes in `data/sample_resumes/`, prints the ranked table alongside a TF-IDF baseline, and writes `outputs/ranked.csv` and `outputs/ranked.json`.

### Frontend development mode
Run `python app.py` in one terminal and `cd frontend && npm run dev` in another, then open `http://localhost:5173` (API calls are proxied to port 8000).

### Where files are written
- `outputs/ranked.csv`, `outputs/ranked.json`: written by `evaluate.py`
- `outputs/uploaded_resumes/`, `outputs/jd_library.json`: written by the web app, ignored by Git

---

## 8. Sample Output (12 Synthetic Resumes — Junior ML Engineer)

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

Notice how the **TF-IDF baseline** ranks the keyword-stuffed `C-004` (`0.2072`) above `C-008` (`0.1748`) and `C-003` (`0.1814`), whereas SHARINGAN penalizes unlisted-only skills and missing experience.

---

## 9. NLP Model Choice, LLM Role & Tradeoffs

- **Is an LLM used?** **No external LLM or paid API key is required.** SHARINGAN intentionally uses a local sentence-embedding model (`sentence-transformers/all-MiniLM-L6-v2`) paired with deterministic Python extraction, negation checks, and transparent scoring—avoiding LLM hallucinations, latency, and API key barriers for evaluators.
- **Why `all-MiniLM-L6-v2`?** Fast, lightweight (384-d), runs locally without API keys, and captures sentence-level semantic similarity across paraphrased project descriptions.
- **Why passage-level instead of full-resume embeddings?** `all-MiniLM-L6-v2` truncates inputs at 256 word pieces; embedding individual resume passages preserves evidence from every section and allows exact passage attribution.
- **Why not rely on embeddings alone?** Embeddings cannot reliably distinguish `Java` vs `JavaScript`, `Podman` vs `Docker`, or `"No experience with Docker"` vs `"Docker experience"`. Deterministic matching + negation checks handle qualification proof, while embeddings provide semantic context.

---

## 10. Responsible AI & Transparency

- Protected attributes (gender, age, religion, caste, photos, institution prestige) are never scored.
- Personal identifiers (name header, email, phone, URLs) are redacted prior to scoring.
- Failed/scanned/corrupted documents are **never** silently given a `0` rejection; they remain unranked and surface in the **Review Center**.
- Missing evidence does not prove lack of a skill; human review is required before any hiring decision.

---

## 11. Testing

Run the automated test suite:
```bash
python -m pytest -v
```
Tests cover PDF/DOCX/TXT parsing, corrupted/scanned files, `Java` vs `JavaScript`, negation handling, experience date extraction, end-to-end scoring & ranking, CSV/JSON exports, and name-swap invariance.

---

## 12. Limitations & Future Improvements

- **Current limitations:** No OCR for scanned PDFs; heuristic section segmentation can be confused by complex multi-column layouts; skill credit does not measure depth/seniority.
- **Future improvements:** Optional local OCR (`pytesseract`) for scanned PDFs, configurable skill taxonomy editor in the UI, and persistent run history storage.
