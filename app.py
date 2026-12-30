"""SHARINGAN Web Server — serves the React UI and connects it to the Python screening engine."""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from sharingan.embeddings import EmbeddingEngine
from sharingan.explanations import compare_candidates
from sharingan.exporter import build_csv_rows, build_json_payload
from sharingan.jd_library import JDLibrary
from sharingan.jd_processor import load_skills_taxonomy, process_job_description
from sharingan.models import JDRequirement, JobDescription
from sharingan.parser import parse_resume
from sharingan.pipeline import run_screening
from sharingan.scorer import ScoringConfig

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
SKILLS_PATH = DATA_DIR / "skills.yaml"
SAMPLE_RESUMES_DIR = DATA_DIR / "sample_resumes"
UPLOAD_DIR = ROOT_DIR / "outputs" / "uploaded_resumes"
LIBRARY_PATH = ROOT_DIR / "outputs" / "jd_library.json"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


def _jd_from_dict(d: dict[str, Any]) -> JobDescription:
    reqs = [JDRequirement(**r) for r in d.get("requirements", [])]
    return JobDescription(
        title=d.get("title", "Target Role"),
        raw_text=d.get("raw_text", ""),
        requirements=reqs,
        required_skills=list(d.get("required_skills", [])),
        preferred_skills=list(d.get("preferred_skills", [])),
        required_experience_years=d.get("required_experience_years"),
        education_requirement=d.get("education_requirement"),
        semantic_passages=list(d.get("semantic_passages", [])),
    )


class AppState:
    """Thread-safe in-memory + persisted state for multi-JD screening sessions."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.skills_tax, self.related_tax = load_skills_taxonomy(SKILLS_PATH)
        self.engine = EmbeddingEngine()
        self.library = JDLibrary(LIBRARY_PATH, self.skills_tax)
        self.jd: JobDescription = _jd_from_dict(self.library.get_active_entry()["job_description"])
        self.staged_files: list[Path] = (
            sorted(p for p in SAMPLE_RESUMES_DIR.iterdir() if p.is_file())
            if SAMPLE_RESUMES_DIR.exists()
            else []
        )
        self.staged_source: str = "samples" if self.staged_files else "none"
        self.last_result: dict[str, Any] | None = None
        self.active_run_id: str | None = None
        self._init_active_run()

    def _init_active_run(self) -> None:
        entry = self.library.get_active_entry()
        runs = entry.get("runs", [])
        if runs:
            latest = runs[0]
            self.active_run_id = latest["run_id"]
            self.last_result = {
                "job_description": self.jd,
                "candidates_data": latest["candidates"],
                "candidates": [],
                "heatmap": latest["heatmap"],
                "audit": latest["audit"],
            }
        elif self.staged_files:
            self._run_and_record()

    def _run_and_record(self) -> None:
        res = run_screening(
            jd_text=self.jd.raw_text,
            resume_paths=self.staged_files,
            skills_yaml_path=SKILLS_PATH,
            jd_override=self.jd,
            embedding_engine=self.engine,
            scoring_config=ScoringConfig(),
        )
        candidates_data = [c.to_dict() for c in res["candidates"]]
        run_rec = self.library.record_run(
            self.library.active_jd_id,
            candidates_data=candidates_data,
            heatmap=res["heatmap"],
            audit=res["audit"],
        )
        res["candidates_data"] = candidates_data
        res["source"] = self.staged_source
        self.last_result = res
        self.active_run_id = run_rec["run_id"]

    def serialize_state(self) -> dict[str, Any]:
        with self.lock:
            res = self.last_result
            if res:
                candidates_data = res.get("candidates_data") or [c.to_dict() for c in res.get("candidates", [])]
                heatmap = res["heatmap"]
                audit = res["audit"]
            else:
                candidates_data = []
                heatmap = {"columns": [], "rows": []}
                audit = {
                    "total_files": 0,
                    "parsed_cleanly_count": 0,
                    "needs_review_count": 0,
                    "failed_count": 0,
                    "ranked_count": 0,
                    "needs_review_items": [],
                    "parsed_cleanly_files": [],
                }
            staged_entries = []
            for p in self.staged_files:
                size = p.stat().st_size if p.exists() else 0
                ext = p.suffix.lower()
                valid = p.exists() and ext in {".pdf", ".docx", ".txt"} and size > 0
                err = None
                if not p.exists():
                    err = "File missing"
                elif ext not in {".pdf", ".docx", ".txt"}:
                    err = f"Unsupported format ({ext or 'none'})"
                elif size == 0:
                    err = "Empty file (0 bytes)"
                staged_entries.append(
                    {"name": p.name, "size": size, "ext": ext.lstrip(".").upper(), "valid": valid, "error": err}
                )
            return {
                "active_jd_id": self.library.active_jd_id,
                "active_run_id": self.active_run_id,
                "jd_library": self.library.list_summaries(),
                "job_description": self.jd.to_dict(),
                "staged_source": self.staged_source,
                "result_source": res.get("source", "unknown") if res else "none",
                "staged_files": staged_entries,
                "candidates": candidates_data,
                "heatmap": heatmap,
                "audit": audit,
                "model_name": self.engine.model_name,
                "model_backend": self.engine.backend_name,
            }


STATE = AppState()


class SharinganHandler(BaseHTTPRequestHandler):
    """HTTP handler serving REST API endpoints and static frontend assets."""

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data: bytes, content_type: str, filename: str | None = None) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/state":
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/export/csv":
            with STATE.lock:
                res = STATE.last_result
                if not res or not res.get("candidates"):
                    if not res or not res.get("candidates_data"):
                        self._send_json({"error": "No screening results yet."}, HTTPStatus.BAD_REQUEST)
                        return
                    import io
                    import pandas as pd

                    rows = []
                    for c in res["candidates_data"]:
                        s = c["score"]
                        rows.append(
                            {
                                "rank": c["rank"] if c["rank"] is not None else "UNRANKED",
                                "candidate_id": c["candidate_id"],
                                "filename": c["filename"],
                                "total": s["total"],
                                "required": s["required_skills"],
                                "preferred": s["preferred_skills"],
                                "semantic": s["semantic_relevance"],
                                "experience": s["experience"],
                                "education": s["education"],
                                "extraction_status": c["extraction_status"],
                                "review_flag": c["needs_review"],
                                "summary": c["explanation_summary"],
                            }
                        )
                    buf = io.StringIO()
                    pd.DataFrame(rows).to_csv(buf, index=False)
                    self._send_bytes(buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", "sharingan_ranked.csv")
                    return
                import io
                import pandas as pd

                df = pd.DataFrame(build_csv_rows(res["candidates"]))
                buf = io.StringIO()
                df.to_csv(buf, index=False)
                self._send_bytes(buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", "sharingan_ranked.csv")
            return

        if path == "/api/export/json":
            with STATE.lock:
                res = STATE.last_result
                if not res:
                    self._send_json({"error": "No screening results yet."}, HTTPStatus.BAD_REQUEST)
                    return
                if res.get("candidates"):
                    payload = build_json_payload(res["candidates"], res["job_description"])
                else:
                    payload = {
                        "project": "SHARINGAN",
                        "job_description": STATE.jd.to_dict(),
                        "candidates": res.get("candidates_data", []),
                    }
                raw = json.dumps(payload, indent=2).encode("utf-8")
                self._send_bytes(raw, "application/json; charset=utf-8", "sharingan_ranked.json")
            return

        if path == "/api/compare":
            qs = parse_qs(parsed.query)
            id_a = qs.get("a", [""])[0]
            id_b = qs.get("b", [""])[0]
            with STATE.lock:
                res = STATE.last_result
                if not res:
                    self._send_json({"error": "No screening results yet."}, HTTPStatus.BAD_REQUEST)
                    return
                if res.get("candidates"):
                    by_id = {c.candidate_id: c for c in res["candidates"]}
                    if id_a not in by_id or id_b not in by_id:
                        self._send_json({"error": "Candidate IDs not found."}, HTTPStatus.NOT_FOUND)
                        return
                    comp = compare_candidates(by_id[id_a], by_id[id_b])
                    self._send_json(comp)
                    return
                # Fallback when loaded from saved run dict
                cands = {c["candidate_id"]: c for c in res.get("candidates_data", [])}
                if id_a not in cands or id_b not in cands:
                    self._send_json({"error": "Candidate IDs not found."}, HTTPStatus.NOT_FOUND)
                    return
                ca, cb = cands[id_a], cands[id_b]
                sa, sb = ca["score"], cb["score"]
                ev_a = {e["req_id"]: e for e in ca["evidence"]}
                ev_b = {e["req_id"]: e for e in cb["evidence"]}
                rows = []
                for req in ca["evidence"]:
                    ea = ev_a.get(req["req_id"])
                    eb = ev_b.get(req["req_id"])
                    pa = ea["earned_points"] if ea else 0.0
                    pb = eb["earned_points"] if eb else 0.0
                    rows.append(
                        {
                            "requirement": req["requirement"],
                            "category": req["category"],
                            "a_status": ea["status"] if ea else "not_found",
                            "b_status": eb["status"] if eb else "not_found",
                            "a_points": pa,
                            "b_points": pb,
                            "delta": round(pa - pb, 2),
                            "note": f"{id_a}: {ea['status'] if ea else 'not_found'} vs {id_b}: {eb['status'] if eb else 'not_found'}",
                        }
                    )
                comp_diffs = {
                    "required": round(sa["required_skills"] - sb["required_skills"], 2),
                    "preferred": round(sa["preferred_skills"] - sb["preferred_skills"], 2),
                    "semantic": round(sa["semantic_relevance"] - sb["semantic_relevance"], 2),
                    "experience": round(sa["experience"] - sb["experience"], 2),
                    "education": round(sa["education"] - sb["education"], 2),
                }
                total_diff = round(sa["total"] - sb["total"], 2)
                sign = 1.0 if total_diff >= 0 else -1.0
                winner_id = None if total_diff == 0 else (id_a if total_diff > 0 else id_b)
                loser_id = None if total_diff == 0 else (id_b if total_diff > 0 else id_a)
                labels = {
                    "required": "Required Skills",
                    "preferred": "Preferred Skills",
                    "semantic": "Semantic Relevance",
                    "experience": "Experience",
                    "education": "Education",
                }
                pos_drivers = sorted(
                    [{"component": labels[k], "delta": round(v * sign, 2)} for k, v in comp_diffs.items() if round(v * sign, 2) > 0],
                    key=lambda x: -x["delta"],
                )
                neg_drivers = sorted(
                    [{"component": labels[k], "delta": round(v * sign, 2)} for k, v in comp_diffs.items() if round(v * sign, 2) < 0],
                    key=lambda x: x["delta"],
                )
                if total_diff == 0:
                    headline = f"{id_a} and {id_b} have identical total scores ({sa['total']})."
                elif pos_drivers:
                    headline = f"{winner_id} leads {loser_id} by {abs(total_diff):g} pts, driven primarily by {pos_drivers[0]['component']} (+{pos_drivers[0]['delta']:g} pts)."
                else:
                    headline = f"{winner_id} and {loser_id} differ by {abs(total_diff):g} pts."
                self._send_json(
                    {
                        "candidate_a": id_a,
                        "candidate_b": id_b,
                        "a_rank": ca["rank"],
                        "b_rank": cb["rank"],
                        "a_total": sa["total"],
                        "b_total": sb["total"],
                        "total_diff": total_diff,
                        "winner_id": winner_id,
                        "loser_id": loser_id,
                        "headline_reason": headline,
                        "positive_drivers": pos_drivers,
                        "negative_drivers": neg_drivers,
                        "component_diffs": comp_diffs,
                        "rows": rows,
                    }
                )
            return

        if FRONTEND_DIST.exists():
            rel = path.lstrip("/") or "index.html"
            target = (FRONTEND_DIST / rel).resolve()
            if not str(target).startswith(str(FRONTEND_DIST.resolve())) or not target.is_file():
                target = FRONTEND_DIST / "index.html"
            ctype, _ = mimetypes.guess_type(str(target))
            self._send_bytes(target.read_bytes(), ctype or "application/octet-stream")
            return

        setup_html = (
            "<html><body style='background:#0b0b0d;color:#f3f2ee;font-family:sans-serif;padding:40px;'>"
            "<h1>SHARINGAN API is running</h1>"
            "<p>Frontend bundle (<code>frontend/dist</code>) was not found.</p>"
            "<pre>cd frontend\nnpm install\nnpm run build</pre>"
            "<p>Then refresh this page.</p></body></html>"
        ).encode("utf-8")
        self._send_bytes(setup_html, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON body: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/jds/create":
            raw_text = body.get("raw_text", "")
            title = body.get("title")
            department = body.get("department", "Custom")
            file_name = body.get("file_name")
            content_b64 = body.get("content_base64")
            if file_name and content_b64:
                with tempfile.TemporaryDirectory() as tmpdir:
                    tmp_path = Path(tmpdir) / Path(file_name).name
                    tmp_path.write_bytes(base64.b64decode(content_b64))
                    doc = parse_resume(tmp_path)
                    if doc.status == "failed" or not doc.text.strip():
                        self._send_json(
                            {"error": f"Could not extract text from JD file: {doc.error or 'Empty file'}"},
                            HTTPStatus.BAD_REQUEST,
                        )
                        return
                    raw_text = doc.text
            if not raw_text.strip():
                self._send_json({"error": "Job description text cannot be empty."}, HTTPStatus.BAD_REQUEST)
                return
            with STATE.lock:
                entry = STATE.library.create_jd(raw_text, title=title, department=department)
                STATE.jd = _jd_from_dict(entry["job_description"])
                STATE.last_result = None
                STATE.active_run_id = None
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/jds/edit":
            jd_id = body.get("jd_id")
            if not jd_id:
                self._send_json({"error": "jd_id is required."}, HTTPStatus.BAD_REQUEST)
                return
            with STATE.lock:
                try:
                    entry = STATE.library.update_jd(
                        jd_id,
                        raw_text=body.get("raw_text"),
                        title=body.get("title"),
                        department=body.get("department"),
                    )
                    if jd_id == STATE.library.active_jd_id:
                        STATE.jd = _jd_from_dict(entry["job_description"])
                except KeyError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
                    return
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/jds/delete":
            jd_id = body.get("jd_id")
            with STATE.lock:
                try:
                    STATE.library.delete_jd(jd_id)
                    entry = STATE.library.get_active_entry()
                    STATE.jd = _jd_from_dict(entry["job_description"])
                    runs = entry.get("runs", [])
                    if runs:
                        latest = runs[0]
                        STATE.active_run_id = latest["run_id"]
                        STATE.last_result = {
                            "job_description": STATE.jd,
                            "candidates_data": latest["candidates"],
                            "candidates": [],
                            "heatmap": latest["heatmap"],
                            "audit": latest["audit"],
                        }
                    else:
                        STATE.last_result = None
                        STATE.active_run_id = None
                except (KeyError, ValueError) as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
                    return
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/jds/select":
            jd_id = body.get("jd_id")
            run_id = body.get("run_id")
            with STATE.lock:
                try:
                    entry = STATE.library.select_jd(jd_id)
                    STATE.jd = _jd_from_dict(entry["job_description"])
                    runs = entry.get("runs", [])
                    chosen = None
                    if run_id:
                        chosen = next((r for r in runs if r["run_id"] == run_id), None)
                    elif runs:
                        chosen = runs[0]
                    if chosen:
                        STATE.active_run_id = chosen["run_id"]
                        STATE.last_result = {
                            "job_description": STATE.jd,
                            "candidates_data": chosen["candidates"],
                            "candidates": [],
                            "heatmap": chosen["heatmap"],
                            "audit": chosen["audit"],
                        }
                    else:
                        STATE.last_result = None
                        STATE.active_run_id = None
                except KeyError as exc:
                    self._send_json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
                    return
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/jd/analyze":
            raw_text = body.get("raw_text", "")
            title = body.get("title")
            if not raw_text.strip():
                self._send_json({"error": "Job description text cannot be empty."}, HTTPStatus.BAD_REQUEST)
                return
            with STATE.lock:
                STATE.jd = process_job_description(raw_text, STATE.skills_tax, title=title)
                STATE.library.update_jd(STATE.library.active_jd_id, jd_override=STATE.jd)
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/jd/update":
            updates = body.get("requirements", [])
            with STATE.lock:
                new_reqs: list[JDRequirement] = []
                req_skills: list[str] = []
                pref_skills: list[str] = []
                for item in updates:
                    orig = item.get("original_category") or item["category"]
                    cat = item["category"]
                    source = "edited by you" if cat != orig else item.get("source", "from text")
                    new_reqs.append(
                        JDRequirement(
                            req_id=item["req_id"],
                            text=item["text"],
                            category=cat,
                            source=source,
                            original_category=orig,
                            highlight_phrase=item.get("highlight_phrase"),
                        )
                    )
                    if cat == "required":
                        req_skills.append(item["text"])
                    elif cat == "preferred":
                        pref_skills.append(item["text"])
                STATE.jd.requirements = new_reqs
                STATE.jd.required_skills = req_skills
                STATE.jd.preferred_skills = pref_skills
                STATE.library.update_jd(STATE.library.active_jd_id, jd_override=STATE.jd)
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/resumes/upload":
            files = body.get("files", [])
            replace_existing = body.get("replace", False)
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            with STATE.lock:
                # Never mix recruiter-uploaded resumes with demonstration sample resumes
                should_replace = replace_existing or STATE.staged_source == "samples"
                if should_replace:
                    for old in UPLOAD_DIR.iterdir():
                        if old.is_file():
                            old.unlink()
                saved: list[Path] = []
                for f in files:
                    name = Path(f["name"]).name
                    content = base64.b64decode(f["content_base64"])
                    dest = UPLOAD_DIR / name
                    dest.write_bytes(content)
                    saved.append(dest)
                # The staged set changes, so earlier results no longer describe it
                STATE.last_result = None
                STATE.active_run_id = None
                if should_replace:
                    STATE.staged_files = saved
                else:
                    existing_names = {p.name for p in STATE.staged_files}
                    for s in saved:
                        if s.name in existing_names:
                            STATE.staged_files = [p for p in STATE.staged_files if p.name != s.name]
                        STATE.staged_files.append(s)
                # The same file uploaded under two names counts once
                seen: set[bytes] = set()
                unique: list[Path] = []
                for staged in STATE.staged_files:
                    digest = hashlib.sha256(staged.read_bytes()).digest()
                    if digest not in seen:
                        seen.add(digest)
                        unique.append(staged)
                STATE.staged_files = unique
                STATE.staged_source = "uploaded" if STATE.staged_files else "none"
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/resumes/load-samples":
            with STATE.lock:
                STATE.staged_files = sorted(p for p in SAMPLE_RESUMES_DIR.iterdir() if p.is_file())
                STATE.staged_source = "samples" if STATE.staged_files else "none"
                STATE.last_result = None
                STATE.active_run_id = None
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/screen":
            with STATE.lock:
                if not STATE.jd.raw_text.strip():
                    self._send_json({"error": "Select a job description first."}, HTTPStatus.BAD_REQUEST)
                    return
                if not any(
                    p.suffix.lower() in {".pdf", ".docx", ".txt"} and p.is_file() and p.stat().st_size > 0
                    for p in STATE.staged_files
                ):
                    self._send_json({"error": "Upload at least one valid PDF, DOCX or TXT resume."}, HTTPStatus.BAD_REQUEST)
                    return
                STATE._run_and_record()
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/review/mark":
            cid = body.get("candidate_id")
            with STATE.lock:
                if STATE.last_result:
                    for c in STATE.last_result.get("candidates", []):
                        if c.candidate_id == cid:
                            c.reviewed = True
                    for c in STATE.last_result.get("candidates_data", []):
                        if c["candidate_id"] == cid:
                            c["reviewed"] = True
                    for item in STATE.last_result["audit"]["needs_review_items"]:
                        if item["candidate_id"] == cid:
                            item["reviewed"] = True
            self._send_json(STATE.serialize_state())
            return

        self._send_json({"error": "Unknown endpoint"}, HTTPStatus.NOT_FOUND)


def _ensure_frontend_dist() -> None:
    """Auto-build frontend/dist on a fresh clone when npm is available."""
    if (FRONTEND_DIST / "index.html").is_file():
        return
    frontend_dir = ROOT_DIR / "frontend"
    npm_exe = shutil.which("npm")
    if not (frontend_dir / "package.json").is_file() or not npm_exe:
        print("Warning: frontend/dist missing and npm not found. Build manually: cd frontend && npm install && npm run build")
        return
    print("Building frontend/dist for first run...")
    try:
        if not (frontend_dir / "node_modules").exists():
            subprocess.run([npm_exe, "install"], cwd=str(frontend_dir), check=True)
        subprocess.run([npm_exe, "run", "build"], cwd=str(frontend_dir), check=True)
    except Exception as exc:
        print(f"Frontend auto-build failed: {exc}")


def main() -> None:
    _ensure_frontend_dist()
    port = int(os.getenv("SHARINGAN_PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), SharinganHandler)
    url = f"http://127.0.0.1:{port}"
    print(f"SHARINGAN server running at {url}")
    if os.getenv("SHARINGAN_OPEN_BROWSER", "0") == "1":
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
