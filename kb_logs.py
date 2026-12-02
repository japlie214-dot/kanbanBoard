#!/usr/bin/env python3
"""kb_logs.py — KanbanBoard v5.2.0 Unified Wide-Event JSONL Logger (Python 3.8+ stdlib).

Implements Stripe-style canonical log lines ("wide events") across:
  - mcp    (mcp_server.py tool calls)
  - hook   (kb_identity_hook.py session/compaction injections)
  - doc    (kb_doc_queue.py / kb_doc_runner.py queue & CLI runs)
  - viewer (viewer.py POST mutations, 4xx/5xx errors, CSRF denials)

Storage: `board/_logs/YYYY-MM-DD.jsonl` (unified daily stream, 7-day auto-retention).
LLM-friendly & safe:
  - One self-contained JSONL line per completed operation with `trace_id` correlation
  - Auto-redacts secrets (CSRF tokens, OTPs, passkeys, nonces, auth headers, passwords, API keys)
  - Caps verbose strings (`summary <= 200`, detail strings `<= 400`) to prevent context bloat
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

RETENTION_DAYS = 7
MAX_SUMMARY_CHARS = 200
MAX_DETAIL_STR_CHARS = 400
MAX_QUERY_LIMIT = 200
VALID_SOURCES = ("mcp", "hook", "doc", "viewer", "system")
VALID_LEVELS = ("info", "warn", "error")

_SECRET_KEY_RE = re.compile(
    r"(token|secret|password|passwd|otp|passkey|nonce|csrf|authorization|api[_-]?key|cookie|hmac|private[_-]?key)",
    re.I,
)
_DATE_FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.jsonl$")

_SEQ_LOCK = threading.Lock()
_LAST_SEQ = 0


def _next_seq(dt: datetime) -> int:
    global _LAST_SEQ
    base_ms = int(dt.timestamp() * 1000)
    with _SEQ_LOCK:
        if abs(base_ms - _LAST_SEQ) < 60_000:
            seq = max(base_ms, _LAST_SEQ + 1)
        else:
            seq = base_ms
        _LAST_SEQ = seq
        return seq


def logs_root(board: Path) -> Path:
    return Path(board).resolve() / "_logs"


def new_trace_id(prefix: str = "tr") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _today_str(now: Optional[datetime] = None) -> str:
    dt = now or datetime.now(timezone.utc)
    return dt.strftime("%Y-%m-%d")


def _iso_utc(now: Optional[datetime] = None) -> str:
    dt = now or datetime.now(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _cap_str(val: str, limit: int) -> str:
    s = str(val or "").replace("\r", " ").replace("\n", " ").strip()
    if len(s) <= limit:
        return s
    return s[: max(0, limit - 3)].rstrip() + "..."


def _sanitize_value(val: Any, key: str = "", depth: int = 0) -> Any:
    if key and _SECRET_KEY_RE.search(key):
        return "[REDACTED]"
    if val is None or isinstance(val, (bool, int, float)):
        return val
    if isinstance(val, str):
        return _cap_str(val, MAX_DETAIL_STR_CHARS)
    if depth >= 3:
        return _cap_str(str(val), MAX_DETAIL_STR_CHARS)
    if isinstance(val, dict):
        out: Dict[str, Any] = {}
        for idx, (k, v) in enumerate(val.items()):
            if idx >= 24:
                out["_truncated_keys"] = len(val) - 24
                break
            ks = str(k)
            out[ks] = _sanitize_value(v, key=ks, depth=depth + 1)
        return out
    if isinstance(val, (list, tuple)):
        items = [_sanitize_value(v, depth=depth + 1) for v in val[:16]]
        if len(val) > 16:
            items.append(f"...+{len(val) - 16} more")
        return items
    return _cap_str(str(val), MAX_DETAIL_STR_CHARS)


def prune_old_logs(board: Path, retention_days: int = RETENTION_DAYS, now: Optional[datetime] = None) -> List[str]:
    """Delete daily `YYYY-MM-DD.jsonl` log files older than `retention_days`."""
    root = logs_root(board)
    if not root.is_dir():
        return []
    ref = (now or datetime.now(timezone.utc)).date()
    cutoff = ref - timedelta(days=max(1, int(retention_days)))
    removed: List[str] = []
    for f in sorted(root.iterdir()):
        if not f.is_file():
            continue
        m = _DATE_FILE_RE.match(f.name)
        if not m:
            continue
        try:
            fdate = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        if fdate < cutoff:
            try:
                f.unlink()
                removed.append(f.name)
            except OSError:
                pass
    return removed


def _append_jsonl_locked(path: Path, line: str) -> None:
    """Append a single UTF-8 JSONL line with a lightweight cross-platform lockfile."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.parent / ".append.lock"
    acquired_fd: Optional[int] = None
    deadline = time.monotonic() + 1.5
    while time.monotonic() < deadline:
        try:
            acquired_fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            # Stale lock guard (> 5s old)
            try:
                if time.time() - lock_path.stat().st_mtime > 5.0:
                    lock_path.unlink()
                    continue
            except OSError:
                pass
            time.sleep(0.01)
        except OSError:
            break
    try:
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")
    finally:
        if acquired_fd is not None:
            try:
                os.close(acquired_fd)
            except OSError:
                pass
            try:
                lock_path.unlink()
            except OSError:
                pass


def emit_event(
    board: Path,
    *,
    source: str,
    event: str,
    ok: bool = True,
    level: Optional[str] = None,
    duration_ms: float = 0.0,
    actor: str = "",
    project: str = "",
    epic: str = "",
    ref: str = "",
    trace_id: str = "",
    summary: str = "",
    error: Optional[Any] = None,
    detail: Optional[Dict[str, Any]] = None,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Emit one canonical wide-event JSONL record into `board/_logs/YYYY-MM-DD.jsonl`."""
    dt = now or datetime.now(timezone.utc)
    src = source if source in VALID_SOURCES else "system"
    lvl = (level or ("info" if ok else "error")).lower()
    if lvl not in VALID_LEVELS:
        lvl = "info" if ok else "error"

    err_obj: Optional[Dict[str, str]] = None
    if error is not None:
        if isinstance(error, BaseException):
            err_obj = {"type": type(error).__name__, "msg": _cap_str(str(error), MAX_DETAIL_STR_CHARS)}
        elif isinstance(error, dict):
            err_obj = {
                "type": _cap_str(str(error.get("type") or "Error"), 64),
                "msg": _cap_str(str(error.get("msg") or error.get("message") or ""), MAX_DETAIL_STR_CHARS),
            }
        else:
            err_obj = {"type": "Error", "msg": _cap_str(str(error), MAX_DETAIL_STR_CHARS)}

    seq = _next_seq(dt)
    record: Dict[str, Any] = {
        "ts": _iso_utc(dt),
        "seq": seq,
        "level": lvl,
        "source": src,
        "event": _cap_str(event, 80),
        "ok": bool(ok),
        "duration_ms": round(float(duration_ms or 0.0), 1),
        "actor": _cap_str(actor, 48),
        "project": _cap_str(project, 64),
        "epic": _cap_str(epic, 64),
        "ref": _cap_str(ref, 96),
        "trace_id": _cap_str(trace_id, 48),
        "summary": _cap_str(summary, MAX_SUMMARY_CHARS),
        "error": err_obj,
        "detail": _sanitize_value(detail or {}) if detail else {},
    }

    day_file = logs_root(board) / f"{_today_str(dt)}.jsonl"
    is_new_day = not day_file.exists()
    _append_jsonl_locked(day_file, json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    if is_new_day:
        prune_old_logs(board, retention_days=RETENTION_DAYS, now=dt)
    return record


def _iter_recent_log_files(board: Path, days: int = RETENTION_DAYS) -> List[Path]:
    root = logs_root(board)
    if not root.is_dir():
        return []
    files: List[Path] = []
    for f in sorted(root.iterdir()):
        if f.is_file() and _DATE_FILE_RE.match(f.name):
            files.append(f)
    return files[-max(1, days) :]


def query_logs(
    board: Path,
    *,
    level: str = "",
    source: str = "",
    project: str = "",
    ref: str = "",
    trace_id: str = "",
    q: str = "",
    limit: int = 50,
    after_seq: int = 0,
) -> Dict[str, Any]:
    """Query recent wide events across daily JSONL files (newest-first unless `after_seq > 0`)."""
    lim = max(1, min(int(limit or 50), MAX_QUERY_LIMIT))
    lvl_f = (level or "").strip().lower()
    src_f = (source or "").strip().lower()
    proj_f = (project or "").strip().lower()
    ref_f = (ref or "").strip().lower()
    tr_f = (trace_id or "").strip().lower()
    q_f = (q or "").strip().lower()

    matched: List[Dict[str, Any]] = []
    for f in _iter_recent_log_files(board):
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for ln in lines:
            if not ln.strip():
                continue
            try:
                rec = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            if after_seq and int(rec.get("seq") or 0) <= after_seq:
                continue
            if lvl_f and str(rec.get("level") or "").lower() != lvl_f:
                continue
            if src_f and str(rec.get("source") or "").lower() != src_f:
                continue
            if proj_f and str(rec.get("project") or "").lower() != proj_f:
                continue
            if ref_f and ref_f not in str(rec.get("ref") or "").lower():
                continue
            if tr_f and str(rec.get("trace_id") or "").lower() != tr_f:
                continue
            if q_f:
                hay = " ".join([
                    str(rec.get("event") or ""),
                    str(rec.get("summary") or ""),
                    str(rec.get("project") or ""),
                    str(rec.get("ref") or ""),
                    json.dumps(rec.get("error") or {}, ensure_ascii=False),
                    json.dumps(rec.get("detail") or {}, ensure_ascii=False),
                ]).lower()
                if q_f not in hay:
                    continue
            matched.append(rec)

    if after_seq:
        out_events = matched[:lim]
    else:
        out_events = list(reversed(matched[-lim:]))

    latest_seq = max((int(e.get("seq") or 0) for e in matched), default=after_seq)
    return {
        "ok": True,
        "events": out_events,
        "total_matched": len(matched),
        "latest_seq": latest_seq,
        "retention_days": RETENTION_DAYS,
    }


def format_llm_digest(events: Iterable[Dict[str, Any]]) -> str:
    """Format events as compact, high-signal JSONL for pasting or returning to an LLM."""
    lines: List[str] = []
    for e in events:
        slim = {
            "ts": e.get("ts"),
            "level": e.get("level"),
            "source": e.get("source"),
            "event": e.get("event"),
            "ok": e.get("ok"),
            "ms": e.get("duration_ms"),
            "project": e.get("project") or None,
            "ref": e.get("ref") or None,
            "trace_id": e.get("trace_id") or None,
            "summary": e.get("summary"),
            "error": e.get("error"),
        }
        slim = {k: v for k, v in slim.items() if v is not None and v != ""}
        lines.append(json.dumps(slim, ensure_ascii=False, separators=(",", ":")))
    return "\n".join(lines)
