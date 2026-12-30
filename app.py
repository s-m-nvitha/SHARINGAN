"""SHARINGAN Web Server — serves the React UI and connects it to the Python screening engine."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import shutil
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
from sharingan.jd_processor import load_skills_taxonomy, process_job_description
from sharingan.models import JDRequirement, JobDescription
from sharingan.pipeline import run_screening
from sharingan.scorer import ScoringConfig

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
SKILLS_PATH = DATA_DIR / "skills.yaml"
DEFAULT_JD_PATH = DATA_DIR / "job_description.txt"
SAMPLE_RESUMES_DIR = DATA_DIR / "sample_resumes"
UPLOAD_DIR = ROOT_DIR / "outputs" / "uploaded_resumes"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"


class AppState:
    """Thread-safe in-memory state for the active screening session."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.skills_tax, self.related_tax = load_skills_taxonomy(SKILLS_PATH)
        self.engine = EmbeddingEngine()
        default_jd_text = DEFAULT_JD_PATH.read_text(encoding="utf-8") if DEFAULT_JD_PATH.exists() else ""
        self.jd: JobDescription = process_job_description(default_jd_text, self.skills_tax)
        self.staged_files: list[Path] = sorted(p for p in SAMPLE_RESUMES_DIR.iterdir() if p.is_file()) if SAMPLE_RESUMES_DIR.exists() else []
        self.last_result: dict[str, Any] | None = None
        self.run_initial_screening()

    def run_initial_screening(self) -> None:
        if self.staged_files:
            self.last_result = run_screening(
                jd_text=self.jd.raw_text,
                resume_paths=self.staged_files,
                skills_yaml_path=SKILLS_PATH,
                jd_override=self.jd,
                embedding_engine=self.engine,
            )

    def serialize_state(self) -> dict[str, Any]:
        with self.lock:
            res = self.last_result
            candidates_data = [c.to_dict() for c in res["candidates"]] if res else []
            return {
                "job_description": self.jd.to_dict(),
                "staged_files": [
                    {"name": p.name, "size": p.stat().st_size if p.exists() else 0}
                    for p in self.staged_files
                ],
                "candidates": candidates_data,
                "heatmap": res["heatmap"] if res else {"columns": [], "rows": []},
                "audit": res["audit"] if res else {
                    "total_files": 0,
                    "parsed_cleanly_count": 0,
                    "needs_review_count": 0,
                    "failed_count": 0,
                    "ranked_count": 0,
                    "needs_review_items": [],
                    "parsed_cleanly_files": [],
                },
                "model_name": self.engine.model_name,
                "model_backend": self.engine.backend_name,
            }


STATE = AppState()


class SharinganHandler(BaseHTTPRequestHandler):
    """HTTP handler serving REST API endpoints and static frontend assets."""

    def log_message(self, format: str, *args: Any) -> None:
        pass  # keep console clean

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
                if not res:
                    self._send_json({"error": "No screening results yet."}, HTTPStatus.BAD_REQUEST)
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
                payload = build_json_payload(res["candidates"], res["job_description"])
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
                by_id = {c.candidate_id: c for c in res["candidates"]}
                if id_a not in by_id or id_b not in by_id:
                    self._send_json({"error": "Candidate IDs not found."}, HTTPStatus.NOT_FOUND)
                    return
                comp = compare_candidates(by_id[id_a], by_id[id_b])
                self._send_json(comp)
            return

        # Serve static React build
        if FRONTEND_DIST.exists():
            rel = path.lstrip("/") or "index.html"
            target = (FRONTEND_DIST / rel).resolve()
            if not str(target).startswith(str(FRONTEND_DIST.resolve())) or not target.is_file():
                target = FRONTEND_DIST / "index.html"
            ctype, _ = mimetypes.guess_type(str(target))
            self._send_bytes(target.read_bytes(), ctype or "application/octet-stream")
            return

        self._send_json({"status": "SHARINGAN API running. Build frontend/dist to serve UI."})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON body: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/jd/analyze":
            raw_text = body.get("raw_text", "")
            title = body.get("title")
            if not raw_text.strip():
                self._send_json({"error": "Job description text cannot be empty."}, HTTPStatus.BAD_REQUEST)
                return
            with STATE.lock:
                STATE.jd = process_job_description(raw_text, STATE.skills_tax, title=title)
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
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/resumes/upload":
            files = body.get("files", [])
            replace_existing = body.get("replace", False)
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            if replace_existing:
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
            with STATE.lock:
                if replace_existing:
                    STATE.staged_files = saved
                else:
                    existing_names = {p.name for p in STATE.staged_files}
                    for s in saved:
                        if s.name in existing_names:
                            STATE.staged_files = [p for p in STATE.staged_files if p.name != s.name]
                        STATE.staged_files.append(s)
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/resumes/load-samples":
            with STATE.lock:
                STATE.staged_files = sorted(p for p in SAMPLE_RESUMES_DIR.iterdir() if p.is_file())
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/screen":
            with STATE.lock:
                if not STATE.staged_files:
                    self._send_json({"error": "No resume files staged for screening."}, HTTPStatus.BAD_REQUEST)
                    return
                STATE.last_result = run_screening(
                    jd_text=STATE.jd.raw_text,
                    resume_paths=STATE.staged_files,
                    skills_yaml_path=SKILLS_PATH,
                    jd_override=STATE.jd,
                    embedding_engine=STATE.engine,
                    scoring_config=ScoringConfig(),
                )
            self._send_json(STATE.serialize_state())
            return

        if path == "/api/review/mark":
            cid = body.get("candidate_id")
            with STATE.lock:
                if STATE.last_result:
                    for c in STATE.last_result["candidates"]:
                        if c.candidate_id == cid:
                            c.reviewed = True
                    for item in STATE.last_result["audit"]["needs_review_items"]:
                        if item["candidate_id"] == cid:
                            item["reviewed"] = True
            self._send_json(STATE.serialize_state())
            return

        self._send_json({"error": "Unknown endpoint"}, HTTPStatus.NOT_FOUND)


def main() -> None:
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
