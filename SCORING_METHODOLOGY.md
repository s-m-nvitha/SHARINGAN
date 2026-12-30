# SHARINGAN — Scoring Methodology

SHARINGAN computes a **100-point job-relevance score** for each successfully parsed resume.
This score is **not** a hiring probability or a prediction of future job performance; it is a deterministic, inspectable summary of how well extracted resume text aligns with the configured job requirements.

---

## 1. Score Components and Weights

| Component | Weight | Purpose |
|---|---:|---|
| Required Skills | 50 | Exact/alias match credit across required skills |
| Preferred Skills | 10 | Exact/alias match credit across preferred skills |
| Semantic Relevance | 25 | Passage-level cosine similarity (`all-MiniLM-L6-v2`) |
| Experience Relevance | 10 | Documented relevant duration vs. JD minimum |
| Education Relevance | 5 | Stated degree requirement match |
| **Total** | **100** | |

All weights and credit rules are centralized in `sharingan/scorer.py` (`ScoringConfig`).

---

## 2. Skill Evidence Credits (Required & Preferred)

For each required or preferred skill, SHARINGAN searches extracted resume passages using canonical names and known aliases (`data/skills.yaml`), while checking for negation (e.g., `"No experience with Docker"` → `not_found`).

| Evidence Status | Credit | Meaning |
|---|---:|---|
| `demonstrated` | 1.0 | Skill appears in `Experience`, `Internships`, or `Projects` |
| `listed` | 0.7 | Skill appears only in `Skills` / `Summary` without project or work demonstration |
| `unreliable` | 0.7 | Skill found in a document with layout/extraction warnings (flagged for human review) |
| `related` | 0.0 | Related transferable technology found (e.g., `Podman` for `Docker`, `TensorFlow` for `PyTorch`); surfaced in the Evidence Ledger for human review |
| `not_found` | 0.0 | No supporting evidence found in extracted text |

$$\text{Required Score} = \frac{1}{|R|} \sum_{r \in R} \text{credit}(r) \times 50$$

$$\text{Preferred Score} = \frac{1}{|P|} \sum_{p \in P} \text{credit}(p) \times 10$$

---

## 3. Semantic Relevance (25 points)

Each job description requirement/sentence $q_i$ is embedded using `sentence-transformers/all-MiniLM-L6-v2` (384-d L2-normalized vectors) and compared against every extracted resume passage $p_j$ via cosine similarity:

$$s_i = \max_{j} \cos(q_i, p_j)$$

Raw cosine similarities are normalized using an initial calibration window $[0.20, 0.70]$:

$$\tilde{s}_i = \operatorname{clip}\left(\frac{s_i - 0.20}{0.50},\ 0,\ 1\right)$$

$$\text{Semantic Score} = \left(\frac{1}{|Q|} \sum_{i=1}^{|Q|} \tilde{s}_i\right) \times 25$$

> **Note:** The thresholds `0.20` and `0.50` are initial design assumptions tested on synthetic data, not universal recruitment standards.

---

## 4. Experience Relevance (10 points)

When the job description specifies a minimum duration $Y_{\text{req}}$ (e.g., `1 year`):

$$\text{Experience Score} = \min\left(\frac{Y_{\text{doc}}}{Y_{\text{req}}},\ 1.0\right) \times 10$$

- Documented durations are calculated strictly from explicit date ranges (e.g., `Jan 2025 - Mar 2026`) or explicit duration statements (`6 months internship`), with overlapping date intervals merged so concurrent roles are not double-counted.
- Accepted date forms: `Jan 2025`, `Jan. 2025`, `Jan '25`, `01/2025`, `2025`, `Jan - Jun 2025`, and `Present`.
- A role counts only if its title or bullets name a JD skill or a technical term (`TECH_RELEVANCE_TOKENS` in `sharingan/extractor.py`); otherwise it contributes nothing. This is a keyword heuristic for technical roles, not a judgement of how relevant the work was.
- Projects outside the Experience and Internships sections add no duration.
- Missing dates are **never invented**; if dates are missing, $Y_{\text{doc}}$ is `None`, Experience scores `0`, and the candidate is flagged for human review.

---

## 5. Education Relevance (5 points)

- Evaluates only whether the stated degree level (e.g., Bachelor's / Master's) is present in extracted education lines.
- Institution prestige, university ranking, and GPA are **never** used as scoring factors.

---

## 6. Worked Example (`C-001` vs `C-004` on Junior ML Engineer)

- **Required skills (6):** Python, Machine Learning, Scikit-learn, PyTorch, SQL, Git ($8.33\text{ pts}$ each)
- **Preferred skills (4):** FastAPI, Docker, NLP, MLflow ($2.5\text{ pts}$ each)

1. **`C-001` (Strong demonstrated resume):**
   - All 6 required skills demonstrated ($6/6 \times 50 = 50.0$)
   - All 4 preferred skills demonstrated ($4/4 \times 10 = 10.0$)
   - Semantic relevance: `12.17 / 25`
   - Experience: 1.25 yrs $\ge$ 1.0 yr $\rightarrow$ `10.0 / 10`
   - Education: B.Tech CS $\rightarrow$ `5.0 / 5`
   - **Total:** `50.0 + 10.0 + 12.17 + 10.0 + 5.0 = 87.17`

2. **`C-004` (Keyword-stuffed resume — skills listed only, no experience):**
   - 6 required skills listed only ($0.7 \times 50 = 35.0$)
   - 4 preferred skills listed only ($0.7 \times 10 = 7.0$)
   - Semantic relevance: `9.65 / 25`
   - Experience: none documented $\rightarrow$ `0.0 / 10`
   - Education: B.Tech IT $\rightarrow$ `5.0 / 5`
   - **Total:** `35.0 + 7.0 + 9.65 + 0.0 + 5.0 = 56.65` (ranked well below demonstrated candidates)

---

## 7. Matching Methods

| Method | Where | Affects the score? |
|---|---|---|
| Keyword and alias matching with negation checks | `matcher.py` | Yes: required and preferred skills |
| Sentence-embedding cosine similarity | `embeddings.py` | Yes: semantic relevance only |
| TF-IDF cosine similarity | `evaluate.py` | No: printed as a baseline for comparison |

Each skill result quotes the resume passage it came from. Similarity alone never grants skill credit.

---

## 8. Seven-Petal Visualisation

The petals are views of the evidence, not extra score components.

| Petal | Derived from |
|---|---|
| Required, Preferred, Experience, Education, Semantic | The matching score component divided by its weight |
| Projects | Share of JD skills shown in experience, internship or project passages |
| Tools & Technologies | Average evidence credit of the tool-type JD skills |

---

## 9. Known Limitations and Bias

- **English and template bias:** unusual wording, headings or layouts can be missed.
- **Technical-role bias:** the experience filter and skill list suit software and data roles.
- **Redaction is partial:** names elsewhere in the text, and indirect signals, can remain.

1. **Skill credit does not measure depth:** Demonstrating Python in one project scores `1.0`, the same as five years of production Python.
2. **Heuristic section segmentation:** Unusual resume templates or multi-column PDFs can scramble section headers; such files are flagged `partial` / `unreliable`.
3. **Calibration sensitivity:** Normalization thresholds and component weights affect close rankings; use the **Compare** screen to inspect sensitivity.
4. **Human review required:** Failed parses (`scanned PDF`, `corrupted DOCX`) receive no rank rather than a `0` rejection, and missing evidence never proves a candidate lacks a skill.
