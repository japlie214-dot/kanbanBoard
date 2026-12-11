"""viewer.py – Scalable loopback HTTP server for the Kanban board web UI (v2.5).

Exposes:
  - GET /                 -> Serves Jira-inspired board.html with ephemeral CSRF token
  - GET /favicon.svg      -> Serves Concept B SVG logo for browser tab favicon
  - GET /assets/logo.svg  -> Serves Concept B SVG logo
  - GET /assets/board.css -> Serves external stylesheet (strict CSP, zero unsafe-inline)
  - GET /assets/board.js  -> Serves external script (strict CSP, zero unsafe-inline)
  - GET /api/board        -> Board JSON (?summary=1 strips heavy bodies/docs for 10x scale)
  - GET /api/ticket?ref=  -> On-demand full ticket detail (body, dag_nodes, execution_log, docs)
  - GET /events           -> Server-Sent Events stream for live board updates
  - GET /health           -> Health check {"ok": true, "mode": "viewer+human-approve", "version": "5.6.1"}
  - POST /api/ticket/manual-approve -> Human-only approval gated by CSRF, Origin, and native OS dialog
"""
from __future__ import annotations

import hashlib
import hmac
import html as html_lib
import json
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

sys.path.insert(0, str(Path(__file__).parent.resolve()))
import kb
import kb_cases
import kb_doc_tts
import kb_version
import kb_identity
import kb_epic
import kb_doc_store
import kb_doc_runner
import kb_doc_queue
import kb_doc_v401
import kb_doc_export
import kb_crud
import kb_history
import kb_qa_metrics
import kb_qa_rules
import kb_logs

HOST = "127.0.0.1"
DEFAULT_PORT = 7890
REPO_ROOT = Path(__file__).parent.resolve()

CSP = (
    "default-src 'none'; style-src 'self'; script-src 'self'; "
    "connect-src 'self'; img-src 'self' data:; media-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def confirm_human_approval_os(ref: str, approver: str, reason: str, action: str = "Approve Kanban ticket to DONE?") -> bool:
    """Require a physical human click on a native OS modal dialog before a human-only ticket change."""
    if os.environ.get("KANBAN_TEST_AUTO_CONFIRM") == "1":
        return True

    prompt = (
        f"{action}\n\n"
        f"Ticket: {ref}\n"
        f"Approver: {approver}\n"
        f"Reason: {reason}\n\n"
        f"Click YES only if YOU slid to approve from the Kanban web app."
    )
    if sys.platform == "win32":
        import ctypes
        MB_YESNO = 0x00000004
        MB_ICONQUESTION = 0x00000020
        MB_DEFBUTTON2 = 0x00000100
        MB_TOPMOST = 0x00040000
        MB_SETFOREGROUND = 0x00010000
        IDYES = 6
        res = ctypes.windll.user32.MessageBoxW(
            0,
            prompt,
            "Kanban Board — Confirm Human Approval",
            MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2 | MB_TOPMOST | MB_SETFOREGROUND,
        )
        return res == IDYES

    if sys.platform == "darwin":
        safe = prompt.replace('"', '\\"')
        script = f'display dialog "{safe}" buttons {{"No", "Yes"}} default button "No"'
        proc = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=60)
        return proc.returncode == 0 and "button returned:Yes" in proc.stdout

    try:
        proc = subprocess.run(
            ["zenity", "--question", "--title=Kanban Board — Confirm Human Approval", f"--text={prompt}"],
            capture_output=True,
            timeout=60,
        )
        return proc.returncode == 0
    except Exception:
        return False


def get_html_page(csrf_token: str) -> str:
    html_file = REPO_ROOT / "resources" / "board.html"
    if not html_file.exists():
        return "<html><body><h1>resources/board.html missing</h1></body></html>"
    template = html_file.read_text(encoding="utf-8")
    return template.replace("__CSRF_TOKEN__", csrf_token, 1)


def board_stamp(board: Path) -> str:
    """Hash timestamps and sizes of board markdown files for fast change detection."""
    entries = []
    if board.exists():
        for root, dirs, files in os.walk(board):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("_doc_sandbox", "_doc_home", "_doc_logo_cache")]
            for f in sorted(files):
                if f.endswith(".md"):
                    p = Path(root) / f
                    try:
                        st = p.stat()
                        entries.append((f, st.st_mtime_ns, st.st_size))
                    except OSError:
                        pass
    return hashlib.sha256(repr(entries).encode("utf-8")).hexdigest()


def _extract_owner_name(owner: Any) -> str:
    if isinstance(owner, str):
        return owner.strip()
    if isinstance(owner, dict):
        for key in ("agent", "agent_id", "owner", "name", "id"):
            val = owner.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return ""


def _normalize_tickets(raw_payload: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Flatten kb.api_board_payload into normalized summary rows + full detail lookup by ref."""
    board_obj = raw_payload.get("board") if isinstance(raw_payload.get("board"), dict) else raw_payload
    projects = board_obj.get("projects") if isinstance(board_obj, dict) else []
    summaries: list[dict[str, Any]] = []
    details_by_ref: dict[str, dict[str, Any]] = {}

    if isinstance(projects, list):
        for proj in projects:
            if not isinstance(proj, dict):
                continue
            pslug = str(proj.get("slug") or proj.get("name") or "").strip()
            pdoc = proj.get("doc") or proj.get("charter") or ""
            epics_map: dict[str, str] = {}
            for ep in proj.get("epics") or []:
                if isinstance(ep, dict):
                    eslug = str(ep.get("slug") or ep.get("name") or "").strip()
                    if eslug:
                        epics_map[eslug] = str(ep.get("doc") or ep.get("spec") or "")

            # Support both proj["tickets"] and proj["epics"][i]["tickets"]
            proj_tickets = list(proj.get("tickets") or [])
            for ep in proj.get("epics") or []:
                if isinstance(ep, dict) and isinstance(ep.get("tickets"), list):
                    eslug = str(ep.get("slug") or ep.get("name") or "").strip()
                    for t in ep["tickets"]:
                        if isinstance(t, dict):
                            tc = dict(t)
                            tc.setdefault("epic", eslug)
                            proj_tickets.append(tc)

            for t in proj_tickets:
                if not isinstance(t, dict):
                    continue
                ref = str(t.get("reference") or t.get("ref") or "").strip()
                if not ref:
                    continue
                eslug = str(t.get("epic") or "").strip()
                dag_nodes = t.get("dag_nodes") if isinstance(t.get("dag_nodes"), list) else (t.get("nodes") if isinstance(t.get("nodes"), list) else [])
                done_cnt = sum(1 for n in dag_nodes if isinstance(n, dict) and (n.get("checked") or n.get("status") == "done"))
                total_cnt = len(dag_nodes)
                owner_name = _extract_owner_name(t.get("owner") or t.get("agent"))
                lease_status = str(t.get("lease_status") or "").strip()
                lease_expired = "expired" in lease_status.lower()

                tpath_str = t.get("path")
                retired = bool(t.get("retired"))
                retired_at = t.get("retired_at")
                retire_reason = t.get("retire_reason") or ""
                purge_days = None
                if tpath_str and Path(tpath_str).is_file() and not retired:
                    try:
                        fmeta, _ = kb_crud.split_frontmatter(Path(tpath_str).read_text(encoding="utf-8"))
                        if fmeta.get("retired"):
                            retired = True
                            retired_at = fmeta.get("retired_at")
                            retire_reason = str(fmeta.get("retire_reason") or "")
                            purge_days = kb_crud.days_until_purge(fmeta)
                    except Exception:
                        pass
                elif retired:
                    purge_days = kb_crud.days_until_purge({"retired": True, "retired_at": retired_at, "purge_after_days": t.get("purge_after_days", 120)})

                summary = {
                    "ref": ref,
                    "retired": retired,
                    "retired_at": retired_at,
                    "retire_reason": retire_reason,
                    "days_until_purge": purge_days,
                    "reference": ref,
                    "id": str(t.get("id") or ref.split("/")[-1]),
                    "project": pslug or ref.split("/")[0],
                    "epic": eslug,
                    "status": kb.normalize_status(str(t.get("status") or "backlog")),
                    "title": str(t.get("title") or ""),
                    "agent": owner_name,
                    "lease_status": lease_status,
                    "lease_expired": lease_expired,
                    "is_rejected": bool(t.get("is_rejected")),
                    "since": str(t.get("since") or ""),
                    "todo_done": done_cnt,
                    "todo_total": total_cnt,
                    "depends": t.get("depends") or [],
                    # v5.6 T009: the arbiter escalated this ticket; only a person decides it (Decide button).
                    "human_required": str(t.get("human_required", "")).lower() == "true"
                    or str(t.get("note") or "").startswith("[ARBITER ESCALATED]"),
                }
                summaries.append(summary)
                details_by_ref[ref] = {
                    **summary,
                    "note": str(t.get("note") or ""),
                    "qa_rejection": t.get("qa_rejection"),
                    "owner": t.get("owner"),
                    "files": t.get("files") or [],
                    "attachments": t.get("attachments") or [],
                    "body": str(t.get("body") or ""),
                    "dag_nodes": dag_nodes,
                    "ready_nodes": t.get("ready_nodes") or [],
                    "execution_log": t.get("execution_log") or [],
                    "project_doc": str(pdoc or ""),
                    "epic_doc": epics_map.get(eslug, ""),
                }

    return summaries, details_by_ref


class BoardCache:
    """Thread-safe stamp-keyed cache so thousands of tickets aren't re-parsed on every HTTP request."""

    def __init__(self, board: Path):
        self.board = board
        self._lock = threading.Lock()
        self._stamp: str | None = None
        self._raw: dict[str, Any] = {}
        self._projects: list[dict[str, Any]] = []
        self._summaries: list[dict[str, Any]] = []
        self._details: dict[str, dict[str, Any]] = {}

    def _refresh_locked(self, stamp: str):
        kb_crud.purge_expired_retired(self.board)
        kb_cases.archive_stale_cases(self.board)
        raw = kb.api_board_payload(self.board)
        summaries, details = _normalize_tickets(raw)
        board_obj = raw.get("board") if isinstance(raw.get("board"), dict) else raw
        counts: dict[str, int] = {}
        for s in summaries:
            p = str(s.get("project") or "")
            counts[p] = counts.get(p, 0) + 1
        proj_list: list[dict[str, Any]] = []
        for proj in (board_obj.get("projects") or []):
            if not isinstance(proj, dict):
                continue
            slug = str(proj.get("slug") or proj.get("name") or "").strip()
            if slug:
                proj_list.append({
                    "slug": slug,
                    "name": str(proj.get("name") or slug),
                    "count": counts.get(slug, 0),
                })
        self._stamp = stamp
        self._raw = raw
        self._projects = proj_list
        self._summaries = summaries
        self._details = details

    def get_summary_payload(self) -> dict[str, Any]:
        stamp = board_stamp(self.board)
        with self._lock:
            if stamp != self._stamp:
                self._refresh_locked(stamp)
            return {
                "ok": True,
                "stamp": self._stamp,
                "board_dir": str(self.board),
                "total": len(self._summaries),
                "projects": self._projects,
                "tickets": self._summaries,
            }

    def get_full_payload(self) -> dict[str, Any]:
        stamp = board_stamp(self.board)
        with self._lock:
            if stamp != self._stamp:
                self._refresh_locked(stamp)
            return self._raw

    def get_ticket(self, ref: str) -> dict[str, Any] | None:
        stamp = board_stamp(self.board)
        with self._lock:
            if stamp != self._stamp:
                self._refresh_locked(stamp)
            return self._details.get(ref)

    def invalidate(self):
        with self._lock:
            self._stamp = None


class KanbanHandler(BaseHTTPRequestHandler):
    server_version = "KanbanViewer/5.6.1"
    sys_version = ""
    timeout = 15

    def log_message(self, fmt, *args):
        if getattr(self.server, "verbose", False):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _headers(self, code: int, size: int, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()

    def _send(self, code: int, body: bytes, ctype: str, head: bool = False):
        self._headers(code, len(body), ctype)
        if not head:
            self.wfile.write(body)

    def _json(self, code: int, obj: dict, head: bool = False):
        if not head and getattr(self, "command", "") == "POST" and self.server.board.is_dir():
            try:
                p = urlsplit(self.path).path
                ok = 200 <= code < 300
                kb_logs.emit_event(
                    self.server.board,
                    source="viewer",
                    event=f"http.post.{p.strip('/').replace('/', '.') or 'root'}",
                    ok=ok,
                    level="info" if ok else ("warn" if code < 500 else "error"),
                    summary=f"POST {p} -> {code}" + (f": {obj.get('error')}" if not ok and obj.get("error") else ""),
                    error=obj.get("error") if not ok else None,
                    detail={"status": code, "path": p},
                )
            except Exception:
                pass
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8", head)

    def _serve_file(self, path: Path, ctype: str, head: bool = False):
        if not path.is_file():
            return self._json(404, {"error": "asset not found"}, head)
        self._send(200, path.read_bytes(), ctype, head)

    def do_GET(self):
        self._handle(head=False)

    def do_HEAD(self):
        self._handle(head=True)

    def _deny(self):
        self._json(405, {"error": "method not allowed: only GET, HEAD and /api/ticket/manual-approve are allowed"}, False)

    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _deny

    def do_POST(self):
        client_ip = self.client_address[0]
        if client_ip not in ("127.0.0.1", "::1", "localhost"):
            return self._json(403, {"ok": False, "error": "forbidden: loopback access only"}, False)

        path = urlsplit(self.path).path
        board = self.server.board

        if path == "/api/ticket/manual-approve":
            ctype = (self.headers.get("Content-Type") or "").lower()
            if not ctype.startswith("application/json"):
                return self._json(415, {"ok": False, "error": "Content-Type must be application/json"}, False)

            port = self.server.server_address[1]
            origin = (self.headers.get("Origin") or "").strip()
            allowed_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
            if origin not in allowed_origins:
                return self._json(403, {"ok": False, "error": "forbidden: invalid Origin header"}, False)

            token = (self.headers.get("X-Kanban-CSRF") or "").strip()
            if not token or not hmac.compare_digest(token, self.server.csrf_token):
                return self._json(403, {"ok": False, "error": "forbidden: invalid or missing CSRF token"}, False)

            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 32768:
                    return self._json(400, {"ok": False, "error": "invalid request body size"}, False)
                body = self.rfile.read(length).decode("utf-8")
                payload = json.loads(body)
            except Exception as e:
                return self._json(400, {"ok": False, "error": f"invalid json payload: {e}"}, False)

            ref = str(payload.get("ref") or "").strip()
            approver = str(payload.get("approver") or "").strip()
            reason = str(payload.get("reason") or "").strip()

            if not ref:
                return self._json(400, {"ok": False, "error": "missing 'ref' parameter"}, False)
            if len(approver) < 2:
                return self._json(400, {"ok": False, "error": "approver name is required (min 2 characters)"}, False)
            if len(reason) < 10:
                return self._json(400, {"ok": False, "error": "approval reason is required (min 10 characters)"}, False)

            if not confirm_human_approval_os(ref, approver, reason):
                return self._json(403, {"ok": False, "error": "approval cancelled or denied at OS confirmation dialog"}, False)

            try:
                res = kb.api_manual_approve(ref, approver, reason, board)
                self.server.cache.invalidate()
                return self._json(200, res, False)
            except (ValueError, FileNotFoundError, PermissionError) as e:
                return self._json(400, {"ok": False, "error": str(e)}, False)
            except Exception as e:
                return self._json(500, {"ok": False, "error": f"server error: {e}"}, False)

        if path == "/api/ticket/human-decide":
            # A person decides a ticket the arbiter escalated (v5.6 T009). Same gates as manual-approve.
            ctype = (self.headers.get("Content-Type") or "").lower()
            if not ctype.startswith("application/json"):
                return self._json(415, {"ok": False, "error": "Content-Type must be application/json"}, False)
            port = self.server.server_address[1]
            origin = (self.headers.get("Origin") or "").strip()
            if origin not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
                return self._json(403, {"ok": False, "error": "forbidden: invalid Origin header"}, False)
            token = (self.headers.get("X-Kanban-CSRF") or "").strip()
            if not token or not hmac.compare_digest(token, self.server.csrf_token):
                return self._json(403, {"ok": False, "error": "forbidden: invalid or missing CSRF token"}, False)
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0 or length > 32768:
                    return self._json(400, {"ok": False, "error": "invalid request body size"}, False)
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception as e:
                return self._json(400, {"ok": False, "error": f"invalid json payload: {e}"}, False)
            ref = str(payload.get("ref") or "").strip()
            decision = str(payload.get("decision") or "").strip().lower()
            approver = str(payload.get("approver") or "").strip()
            reason = str(payload.get("reason") or "").strip()
            if not ref or decision not in kb.HUMAN_DECISIONS or len(approver) < 2 or len(reason) < 10:
                return self._json(400, {"ok": False, "error": "need ref, decision (approve|build|backlog), approver (>= 2) and reason (>= 10)"}, False)
            action = {"approve": "Approve escalated Kanban ticket to DONE?",
                      "build": "Send escalated Kanban ticket back to BUILD?",
                      "backlog": "Move escalated Kanban ticket to BACKLOG?"}[decision]
            if not confirm_human_approval_os(ref, approver, reason, action):
                return self._json(403, {"ok": False, "error": "decision cancelled or denied at OS confirmation dialog"}, False)
            try:
                res = kb.api_human_decide(ref, decision, approver, reason, board)
                self.server.cache.invalidate()
                return self._json(200, res, False)
            except (ValueError, FileNotFoundError, PermissionError) as e:
                return self._json(400, {"ok": False, "error": str(e)}, False)
            except Exception as e:
                return self._json(500, {"ok": False, "error": f"server error: {e}"}, False)

        if path in ("/api/ticket/retire", "/api/ticket/restore"):
            ctype = (self.headers.get("Content-Type") or "").lower()
            if not ctype.startswith("application/json"):
                return self._json(415, {"ok": False, "error": "Content-Type must be application/json"}, False)
            port = self.server.server_address[1]
            origin = (self.headers.get("Origin") or "").strip()
            if origin not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
                return self._json(403, {"ok": False, "error": "forbidden: invalid Origin header"}, False)
            token = (self.headers.get("X-Kanban-CSRF") or "").strip()
            if not token or not hmac.compare_digest(token, self.server.csrf_token):
                return self._json(403, {"ok": False, "error": "forbidden: invalid or missing CSRF token"}, False)
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                ref = str(payload.get("ref") or "").strip()
                if path == "/api/ticket/retire":
                    reason = str(payload.get("reason") or "").strip()
                    res = kb_crud.api_retire(ref, reason, board)
                else:
                    res = kb_crud.api_restore(ref, board)
                self.server.cache.invalidate()
                return self._json(200, res, False)
            except (ValueError, FileNotFoundError, PermissionError) as e:
                return self._json(400, {"ok": False, "error": str(e)}, False)
            except Exception as e:
                return self._json(500, {"ok": False, "error": f"server error: {e}"}, False)

        if path in ("/api/version/bump", "/api/doc/config", "/api/doc/feedback", "/api/doc/show/generate", "/api/doc/tell/refresh", "/api/doc/revert", "/api/doc/queue/retry", "/api/case/reply", "/api/epic/state"):
            ctype = (self.headers.get("Content-Type") or "").lower()
            if not ctype.startswith("application/json"):
                return self._json(415, {"ok": False, "error": "Content-Type must be application/json"}, False)
            port = self.server.server_address[1]
            origin = (self.headers.get("Origin") or "").strip()
            if origin not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
                return self._json(403, {"ok": False, "error": "forbidden: invalid Origin header"}, False)
            token = (self.headers.get("X-Kanban-CSRF") or "").strip()
            if not token or not hmac.compare_digest(token, self.server.csrf_token):
                return self._json(403, {"ok": False, "error": "forbidden: invalid or missing CSRF token"}, False)
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                if path == "/api/version/bump":
                    proj = str(payload.get("project") or "").strip()
                    ver = str(payload.get("version") or "").strip()
                    by = str(payload.get("bumped_by") or "Boss").strip()
                    note = str(payload.get("note") or "").strip()
                    res = kb_version.bump_project_version(self.server.board, proj, ver, bumped_by=by, note=note)
                    cfg = kb_doc_store.load_effective_config(self.server.board, proj)
                    if cfg.get("auto_tell_on_bump", True):
                        kb_doc_queue.start_background_worker(self.server.board, kb_doc_runner.run_queued_job)
                        res["job"] = kb_doc_queue.enqueue_job(
                            self.server.board,
                            project=proj,
                            mode="tell",
                            version=res["new_version"],
                            shipped_tickets=res["shipped_tickets"],
                            reason="web_version_bump",
                        )
                    return self._json(200, res, False)
                if path == "/api/doc/config":
                    scope = str(payload.get("scope") or "global").strip().lower()
                    patch = payload.get("config") or {}
                    if scope == "project" and payload.get("project"):
                        saved = kb_doc_store.save_project_config(self.server.board, str(payload["project"]), patch)
                    else:
                        saved = kb_doc_store.save_global_config(self.server.board, patch)
                    return self._json(200, {"ok": True, "config": saved}, False)
                if path == "/api/doc/feedback":
                    fb = kb_doc_store.add_feedback(
                        self.server.board,
                        str(payload.get("project") or "").strip(),
                        str(payload.get("text") or ""),
                        section=str(payload.get("section") or "global"),
                        author=str(payload.get("author") or "Boss"),
                        target=str(payload.get("target") or "tell"),
                    )
                    return self._json(200, {"ok": True, "feedback": fb}, False)
                if path == "/api/doc/tell/refresh":
                    proj = str(payload.get("project") or "").strip()
                    vstate = kb_version.load_version_state(self.server.board, proj)
                    if vstate.get("version") == "V0.0.0":
                        return self._json(400, {"ok": False, "error": "Bump version past V0.0.0 first."}, False)
                    hist = vstate.get("history") or []
                    latest_tickets = list((hist[-1] or {}).get("tickets") or []) if hist else []
                    kb_doc_queue.start_background_worker(self.server.board, kb_doc_runner.run_queued_job)
                    job = kb_doc_queue.enqueue_job(
                        self.server.board,
                        project=proj,
                        mode="tell",
                        version=vstate["version"],
                        shipped_tickets=payload.get("shipped_tickets") or latest_tickets,
                        reason="boss_feedback_refresh",
                    )
                    return self._json(202, {"ok": True, "job": job}, False)
                if path == "/api/doc/revert":
                    res = kb_doc_v401.revert_section(self.server.board, str(payload.get("project") or "").strip(), str(payload.get("slug") or "").strip(), payload.get("snapshot_id"))
                    return self._json(200, res, False)
                if path == "/api/doc/queue/retry":
                    kb_doc_queue.start_background_worker(self.server.board, kb_doc_runner.run_queued_job)
                    job = kb_doc_queue.retry_job_now(self.server.board, str(payload.get("job_id") or "").strip())
                    if not job:
                        return self._json(404, {"ok": False, "error": "job not found or not retryable"}, False)
                    return self._json(200, {"ok": True, "job": job}, False)
                if path == "/api/epic/state":
                    proj = str(payload.get("project") or "").strip()
                    ep = str(payload.get("epic") or "").strip()
                    st = str(payload.get("state") or "").strip()
                    try:
                        res = kb_epic.set_epic_state(self.server.board, proj, ep, st)
                        self.server.cache.invalidate()
                        return self._json(200, res, False)
                    except (ValueError, FileNotFoundError) as e:
                        return self._json(400, {"ok": False, "error": str(e)}, False)

                if path == "/api/case/reply":
                    cid = str(payload.get("id") or "").strip()
                    author = str(payload.get("author") or "Boss").strip()
                    text = str(payload.get("body") or "").strip()
                    res = kb_cases.api_case_reply(case_id=cid, author=author, body=text, board=self.server.board)
                    return self._json(200, res, False)
                if path == "/api/doc/show/generate":
                    proj = str(payload.get("project") or "").strip()
                    slug = str(payload.get("slug") or "").strip()
                    kb_doc_store.read_section(self.server.board, proj, slug)
                    kb_doc_queue.start_background_worker(self.server.board, kb_doc_runner.run_queued_job)
                    job = kb_doc_queue.enqueue_job(
                        self.server.board,
                        project=proj,
                        mode="show",
                        slug=slug,
                        reason="boss_show_generate",
                    )
                    return self._json(202, {"ok": True, "job": job}, False)
            except (ValueError, FileNotFoundError) as e:
                return self._json(400, {"ok": False, "error": str(e)}, False)
            except Exception as e:
                return self._json(500, {"ok": False, "error": f"server error: {e}"}, False)

        return self._deny()

    def _handle(self, head: bool):
        parsed = urlsplit(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            html = get_html_page(self.server.csrf_token)
            return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8", head)

        if path in ("/favicon.svg", "/assets/logo.svg"):
            return self._serve_file(REPO_ROOT / "assets" / "logo.svg", "image/svg+xml", head)

        if path == "/assets/board.css":
            return self._serve_file(REPO_ROOT / "resources" / "board.css", "text/css; charset=utf-8", head)

        if path == "/assets/board.js":
            return self._serve_file(REPO_ROOT / "resources" / "board.js", "application/javascript; charset=utf-8", head)

        if path in ("/health", "/api/health"):
            return self._json(
                200,
                {
                    "ok": True,
                    "mode": "viewer+human-approve",
                    "version": "5.6.1",
                    "port": self.server.server_address[1],
                },
                head,
            )

        if path == "/api/board":
            if qs.get("summary", ["0"])[0] in ("1", "true"):
                return self._json(200, self.server.cache.get_summary_payload(), head)
            return self._json(200, self.server.cache.get_full_payload(), head)

        if path == "/api/cases":
            return self._json(
                200,
                kb_cases.api_case_list(
                    self.server.board,
                    ticket=(qs.get("ticket") or [None])[0],
                    project=(qs.get("project") or [None])[0],
                    epic=(qs.get("epic") or [None])[0],
                    kind=(qs.get("kind") or [None])[0],
                    page=int((qs.get("page") or ["1"])[0] or 1),
                    page_size=int((qs.get("page_size") or ["20"])[0] or 20),
                ),
                head,
            )

        if path == "/api/case":
            cid = (qs.get("id") or [""])[0].strip()
            if not cid:
                return self._json(400, {"ok": False, "error": "missing id"}, head)
            try:
                return self._json(200, kb_cases.api_case_show(cid, self.server.board), head)
            except FileNotFoundError as e:
                return self._json(404, {"ok": False, "error": str(e)}, head)

        if path == "/api/qa-rules":
            rules = kb_qa_rules.read(self.server.board)
            return self._json(200, {"ok": True, **rules, "history": kb_qa_rules.history(self.server.board)[-100:]}, head)

        if path == "/api/qa-metrics":
            proj = (qs.get("project") or [""])[0].strip() or None
            since = (qs.get("since") or [""])[0].strip() or None
            try:
                return self._json(200, {"ok": True, **kb_qa_metrics.compute(self.server.board, project=proj, since=since)}, head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/history":
            ref = (qs.get("ref") or [""])[0].strip()
            if not ref:
                return self._json(400, {"ok": False, "error": "missing ref"}, head)
            return self._json(200, {"ok": True, "ref": ref, "history": kb_history.read_history(ref, self.server.board)}, head)

        if path.startswith("/doc-shared/"):
            fname = path[len("/doc-shared/"):].strip("/")
            shared_root = (REPO_ROOT / "doc_shared").resolve()
            shared_file = (shared_root / fname).resolve()
            if shared_root not in shared_file.parents or not shared_file.is_file():
                return self._json(404, {"ok": False, "error": "shared asset not found"}, head)
            ctype = "text/css; charset=utf-8" if fname.endswith(".css") else ("application/javascript; charset=utf-8" if fname.endswith(".js") else "text/html; charset=utf-8")
            return self._send(200, shared_file.read_bytes(), ctype, head)

        if path in ("/assets/v4_nav.css", "/assets/v4_nav.js"):
            fname = path[len("/assets/"):]
            ctype = "text/css; charset=utf-8" if fname.endswith(".css") else "application/javascript; charset=utf-8"
            return self._serve_file(REPO_ROOT / "resources" / fname, ctype, head)

        if path == "/api/version/history":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            try:
                cfg = kb_doc_store.load_effective_config(self.server.board, proj)
                return self._json(200, kb_version.get_version_history(self.server.board, proj, config=cfg), head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/config":
            proj = (qs.get("project") or [""])[0].strip() or None
            try:
                return self._json(200, {
                    "ok": True,
                    "global": kb_doc_store.load_global_config(self.server.board),
                    "effective": kb_doc_store.load_effective_config(self.server.board, proj),
                    "runs": kb_doc_queue.list_all_runs(self.server.board, project=proj, limit=25),
                }, head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/status":
            proj = (qs.get("project") or [""])[0].strip() or None
            return self._json(200, kb_doc_queue.get_queue_status(self.server.board, project=proj), head)

        if path == "/api/doc/logs":
            proj = (qs.get("project") or [""])[0].strip() or None
            try:
                limit = max(1, min(200, int((qs.get("limit") or ["80"])[0] or 80)))
                return self._json(200, kb_doc_queue.list_all_logs(self.server.board, project=proj, limit=limit), head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/snapshots":
            proj = (qs.get("project") or [""])[0].strip()
            slug = (qs.get("slug") or [""])[0].strip()
            try:
                return self._json(200, {"ok": True, "snapshots": kb_doc_v401.list_snapshots(self.server.board, proj, slug)}, head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/export/print.css":
            return self._send(200, kb_doc_export.FORMAL_PRINT_CSS.encode("utf-8"), "text/css; charset=utf-8", head)

        if path == "/api/doc/export/html":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            try:
                html_doc = kb_doc_export.build_offline_html(self.server.board, proj)
                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/export/print-html":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            try:
                html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)
                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/export/pdf":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            try:
                res = kb_doc_export.export_tell_pdf(self.server.board, proj)
                if res.get("ok"):
                    return self._send(200, Path(res["pdf_path"]).read_bytes(), "application/pdf", head)
                html_doc = kb_doc_export.build_formal_tell_print_html(self.server.board, proj, inline_css=False)
                return self._send(200, html_doc.encode("utf-8"), "text/html; charset=utf-8", head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/manifest":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            try:
                return self._json(200, kb_doc_store.load_manifest(self.server.board, proj), head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/section":
            proj = (qs.get("project") or [""])[0].strip()
            slug = (qs.get("slug") or [""])[0].strip()
            try:
                return self._json(200, kb_doc_store.read_section(self.server.board, proj, slug), head)
            except (FileNotFoundError, ValueError) as e:
                return self._json(404, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/show.js":
            proj = (qs.get("project") or [""])[0].strip()
            slug = (qs.get("slug") or [""])[0].strip()
            try:
                sec = kb_doc_store.read_section(self.server.board, proj, slug)
                if not sec.get("has_show") or not sec.get("show_js"):
                    return self._json(404, {"ok": False, "error": "SHOW module not generated"}, head)
                # [v5.3.0] Cache-Control: no-store via bust query
                return self._send(200, sec["show_js"].encode("utf-8"), "application/javascript; charset=utf-8", head)
            except (FileNotFoundError, ValueError) as e:
                return self._json(404, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/audio":
            proj = (qs.get("project") or [""])[0].strip()
            slug = (qs.get("slug") or [""])[0].strip()
            fname = (qs.get("file") or ["manifest.json"])[0].strip()
            try:
                f = kb_doc_tts.resolve_audio_file(self.server.board, proj, slug, fname)
                if not f:
                    return self._json(404, {"ok": False, "error": "audio asset not found"}, head)
                ctype = "application/json; charset=utf-8" if fname.endswith(".json") else "audio/wav"
                return self._send(200, f.read_bytes(), ctype, head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/doc/overrides.css":
            proj = (qs.get("project") or [""])[0].strip()
            css = kb_doc_store.read_overrides_css(self.server.board, proj) if proj else ""
            return self._send(200, css.encode("utf-8"), "text/css; charset=utf-8", head)

        if path == "/api/doc/feedback":
            proj = (qs.get("project") or [""])[0].strip()
            if not proj:
                return self._json(400, {"ok": False, "error": "missing project"}, head)
            cfg = kb_doc_store.load_effective_config(self.server.board, proj)
            kb_doc_store.purge_expired_feedback(self.server.board, proj, int(cfg.get("feedback_retention_days", 120)))
            return self._json(200, {"ok": True, "feedback": kb_doc_store.list_feedback(self.server.board, proj)}, head)

        if path == "/assets/v402_app.css":
            return self._serve_file(REPO_ROOT / "resources" / "v402_app.css", "text/css; charset=utf-8", head)

        if path.startswith("/assets/app/"):
            fname = path[len("/assets/app/"):].strip("/")
            app_root = (REPO_ROOT / "resources" / "app").resolve()
            app_file = (app_root / fname).resolve()
            if not fname.endswith(".js") or app_root not in app_file.parents or not app_file.is_file():
                return self._json(404, {"ok": False, "error": "app module not found"}, head)
            return self._send(200, app_file.read_bytes(), "application/javascript; charset=utf-8", head)

        if path.startswith("/doc/"):
            raw_proj = unquote(path[len("/doc/"):].strip("/"))
            tpl = REPO_ROOT / "doc_shared" / "starter-template.html"
            if not raw_proj or not tpl.is_file():
                return self._json(404, {"ok": False, "error": "doc template or project missing"}, head)
            try:
                proj = kb_doc_store._validate_project(raw_proj)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)
            safe_proj = html_lib.escape(proj, quote=True)
            page = tpl.read_text(encoding="utf-8").replace("__PROJECT__", safe_proj).replace("__CSRF_TOKEN__", self.server.csrf_token)
            return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8", head)

        if path == "/assets/v500_identity.css":
            return self._serve_file(REPO_ROOT / "resources" / "v500_identity.css", "text/css; charset=utf-8", head)

        if path == "/assets/v500_identity.js":
            return self._serve_file(REPO_ROOT / "resources" / "v500_identity.js", "application/javascript; charset=utf-8", head)

        if path.startswith("/identity/"):
            return self._send(200, '<!DOCTYPE html><html lang="en" data-theme="dark"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/><title>Project Identity — KanbanBoard</title><link rel="icon" type="image/svg+xml" href="/favicon.svg"/><link rel="stylesheet" href="/assets/v500_identity.css"/></head><body><header class="v5-topbar"><div class="v5-brand"><a class="v5-mark" href="/" title="Back to Board"><img src="/assets/logo.svg" alt="KanbanBoard" width="28" height="28" class="v5-logo-img"/></a><div class="v5-crumb">board / <strong id="v5-crumb-proj">project</strong> / identity</div></div><nav class="v5-tabs" id="v5-tabs" role="tablist"></nav><button type="button" id="v5-btn-theme" class="v5-pill">◐ Dark / Light</button></header><main class="v5-wrap" id="v5-main"></main><div id="v5-toast" class="v5-toast v5-hidden"></div><script src="/assets/v500_identity.js" defer></script></body></html>'.encode("utf-8"), "text/html; charset=utf-8", head)

        if path == "/assets/v510_epics.css":
            return self._serve_file(REPO_ROOT / "resources" / "v510_epics.css", "text/css; charset=utf-8", head)

        if path == "/api/epics":
            proj = (qs.get("project") or [""])[0].strip()
            try:
                return self._json(200, kb_epic.list_epics(self.server.board, proj), head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/assets/v520_logs.css":
            return self._serve_file(REPO_ROOT / "resources" / "v520_logs.css", "text/css; charset=utf-8", head)

        if path == "/api/logs":
            try:
                q_lim = int((qs.get("limit") or ["100"])[0] or 100)
            except (TypeError, ValueError):
                q_lim = 100
            try:
                q_after = int((qs.get("after_seq") or ["0"])[0] or 0)
            except (TypeError, ValueError):
                q_after = 0
            res = kb_logs.query_logs(
                self.server.board,
                level=(qs.get("level") or [""])[0],
                source=(qs.get("source") or [""])[0],
                project=(qs.get("project") or [""])[0],
                ref=(qs.get("ref") or [""])[0],
                trace_id=(qs.get("trace_id") or [""])[0],
                q=(qs.get("q") or [""])[0],
                limit=q_lim,
                after_seq=q_after,
            )
            return self._json(200, res, head)

        if path == "/api/logs/stream":
            return self._logs_stream(qs, head)

        if path == "/doc_shared/v530_doc.css":
            return self._serve_file(REPO_ROOT / "doc_shared" / "v530_doc.css", "text/css; charset=utf-8", head)

        if path == "/doc_shared/v530_doc_enhancer.js":
            return self._serve_file(REPO_ROOT / "doc_shared" / "v530_doc_enhancer.js", "application/javascript; charset=utf-8", head)

        if path == "/api/identity":
            proj = (qs.get("project") or [""])[0].strip()
            try:
                return self._json(200, kb_identity.identity_web_payload(self.server.board, proj), head)
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)}, head)

        if path == "/api/ticket":
            ref = (qs.get("ref") or [""])[0].strip()
            if not ref:
                return self._json(400, {"ok": False, "error": "missing ref query parameter"}, head)
            detail = self.server.cache.get_ticket(ref)
            if detail is None:
                return self._json(404, {"ok": False, "error": f"ticket not found: {ref}"}, head)
            return self._json(200, {"ok": True, "ticket": detail}, head)

        if path in ("/events", "/api/events"):
            return self._events(head)

        return self._json(404, {"error": "not found"}, head)

    def _logs_stream(self, qs, head: bool):
        if head:
            return self._send(200, b"", "text/event-stream; charset=utf-8", True)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        try:
            cursor = int((qs.get("after_seq") or ["0"])[0] or 0)
        except (TypeError, ValueError):
            cursor = 0
        try:
            while not self.server.closing.is_set():
                batch = kb_logs.query_logs(self.server.board, after_seq=cursor, limit=50)
                evs = batch.get("events") or []
                if evs:
                    for ev in evs:
                        cursor = max(cursor, int(ev.get("seq") or 0))
                        line = f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")
                        self.wfile.write(line)
                else:
                    self.wfile.write(b": keepalive\n\n")
                self.wfile.flush()
                if self.server.closing.wait(1.0):
                    break
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def _events(self, head: bool):
        if head:
            return self._send(200, b"", "text/event-stream; charset=utf-8", True)
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.end_headers()

            previous = None
            board = self.server.board
            while not self.server.closing.is_set():
                stamp = board_stamp(board)
                data = f"data: {stamp}\n\n" if stamp != previous else ": keepalive\n\n"
                self.wfile.write(data.encode("ascii"))
                self.wfile.flush()
                previous = stamp
                if self.server.closing.wait(1.5):
                    break
        except OSError:
            pass


class KanbanServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        super().handle_error(request, client_address)

    def __init__(self, board: Path, port: int = DEFAULT_PORT, verbose: bool = False):
        self.board = board
        self.verbose = verbose
        self.closing = threading.Event()
        self.csrf_token = secrets.token_hex(24)
        self.cache = BoardCache(board)
        kb_doc_queue.start_background_worker(board, kb_doc_runner.run_queued_job)
        super().__init__((HOST, port), KanbanHandler)

    def server_close(self):
        self.closing.set()
        kb_doc_runner.terminate_active_processes()
        kb_doc_queue.stop_background_worker(timeout=2.0)
        try:
            self.shutdown()
        except Exception:
            pass
        super().server_close()


def find_available_server(board: Path, preferred_port: int = DEFAULT_PORT, max_attempts: int = 10, verbose: bool = False) -> tuple[KanbanServer, int]:
    for offset in range(max_attempts):
        port = preferred_port + offset
        try:
            server = KanbanServer(board, port, verbose)
            return server, port
        except OSError:
            if offset == max_attempts - 1:
                raise OSError(f"Unable to bind Kanban server to any port in range {preferred_port}-{preferred_port + max_attempts - 1}")
            continue
    raise OSError("No port available")


def run_server(board: Path, port: int = DEFAULT_PORT, open_browser: bool = True, verbose: bool = False):
    server, bound_port = find_available_server(board, port, verbose=verbose)
    url = f"http://{HOST}:{bound_port}"
    print(f"Kanban Board Viewer v5.6.1 running at: {url}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Kanban Board HTTP Server v2.5")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on (default 7890)")
    parser.add_argument("--board-root", default=None, help="Explicit path to board/ directory")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically launch web browser")
    args = parser.parse_args()

    board_path = Path(args.board_root).resolve() if args.board_root else kb.board_root()
    board_path.mkdir(parents=True, exist_ok=True)
    run_server(board_path, port=args.port, open_browser=not args.no_browser)
