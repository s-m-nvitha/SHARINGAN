"""CLI runner and TF-IDF baseline comparison for SHARINGAN."""

from __future__ import annotations

import argparse
import math
import re
from collections import Counter
from pathlib import Path

from sharingan.embeddings import EmbeddingEngine
from sharingan.exporter import export_csv, export_json
from sharingan.pipeline import run_screening


def compute_tfidf_baseline(jd_text: str, candidates: list) -> dict[str, float]:
    """Compute a simple TF-IDF cosine similarity baseline for comparison against MiniLM."""
    rankable = [c for c in candidates if c.extraction_status != "failed" and c.redacted_text.strip()]
    if not rankable:
        return {}

    docs = [jd_text] + [c.redacted_text for c in rankable]
    tokenized = [re.findall(r"[a-z0-9_+#]+", d.lower()) for d in docs]
    n_docs = len(tokenized)
    df: Counter[str] = Counter()
    for toks in tokenized:
        df.update(set(toks))

    def tfidf_vec(toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        total = max(len(toks), 1)
        return {
            term: (count / total) * (math.log((1 + n_docs) / (1 + df[term])) + 1.0)
            for term, count in tf.items()
        }

    vecs = [tfidf_vec(t) for t in tokenized]
    jd_vec = vecs[0]
    jd_norm = math.sqrt(sum(v * v for v in jd_vec.values())) or 1.0

    scores: dict[str, float] = {}
    for cand, c_vec in zip(rankable, vecs[1:]):
        c_norm = math.sqrt(sum(v * v for v in c_vec.values())) or 1.0
        dot = sum(jd_vec.get(k, 0.0) * v for k, v in c_vec.items())
        scores[cand.candidate_id] = round(dot / (jd_norm * c_norm), 4)
    return scores


def main() -> None:
    parser = argparse.ArgumentParser(description="SHARINGAN Explainable Resume Screening CLI")
    parser.add_argument("--jd", default="data/job_description.txt", help="Path to job description text file")
    parser.add_argument("--resumes", default="data/sample_resumes", help="Folder of resume files")
    parser.add_argument("--skills", default="data/skills.yaml", help="Path to skills taxonomy YAML")
    parser.add_argument("--out", default="outputs", help="Output directory for CSV/JSON")
    args = parser.parse_args()

    jd_text = Path(args.jd).read_text(encoding="utf-8")
    resume_dir = Path(args.resumes)
    resume_paths = sorted(p for p in resume_dir.iterdir() if p.is_file())

    engine = EmbeddingEngine()
    result = run_screening(
        jd_text=jd_text,
        resume_paths=resume_paths,
        skills_yaml_path=args.skills,
        embedding_engine=engine,
    )
    candidates = result["candidates"]
    jd = result["job_description"]

    out_dir = Path(args.out)
    csv_path = export_csv(candidates, out_dir / "ranked.csv")
    json_path = export_json(candidates, jd, out_dir / "ranked.json")

    tfidf_scores = compute_tfidf_baseline(jd_text, candidates)

    print(f"\nSHARINGAN Screening Complete — {jd.title}")
    print(f"Embedding model: {engine.model_name} (active backend: {engine.backend_name})")
    print(
        f"Processed {len(candidates)} resumes | Ranked: {result['audit']['ranked_count']} "
        f"| Need review: {result['audit']['needs_review_count']}\n"
    )
    print(f"{'Rank':<6} {'ID':<10} {'Total':<8} {'Req':<6} {'Pref':<6} {'Sem':<6} {'Exp':<6} {'Edu':<6} {'TF-IDF':<8} {'Status'}")
    print("-" * 85)
    for c in candidates:
        rank_str = str(c.rank) if c.rank is not None else "-"
        tfidf = tfidf_scores.get(c.candidate_id, 0.0)
        print(
            f"{rank_str:<6} {c.candidate_id:<10} {c.score.total:<8.2f} "
            f"{c.score.required_skills:<6.1f} {c.score.preferred_skills:<6.1f} "
            f"{c.score.semantic_relevance:<6.1f} {c.score.experience:<6.1f} "
            f"{c.score.education:<6.1f} {tfidf:<8.4f} {c.extraction_status}"
        )

    print(f"\nExported CSV:  {csv_path}")
    print(f"Exported JSON: {json_path}")


if __name__ == "__main__":
    main()
