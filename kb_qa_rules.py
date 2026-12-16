"""kb_qa_rules.py - The board's shared QA notebook, <board>/QA.md (v5.6 T008).

One file per board, never in a project repo. Workers and kb-qa both read and
write it: House rules (the standard every ticket must meet), Builder notes
(intent, style, deliberate trade-offs) and Reviewer notes (problems kb-qa keeps
seeing). kb-qa receives it automatically in every `kanban_qa start`.

Every change goes through `edit` (or `create` once, when the file does not
exist yet) with the ticket it belongs to and a reason, and is logged in
<board>/.qa_rules_history.jsonl. kb-qa sees the edits made by the ticket under
review and treats one that weakens a House rule as a finding.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Optional

import kb_fs
import kb_qa_rounds

FILE_NAME = "QA.md"
HISTORY_NAME = ".qa_rules_history.jsonl"
MAX_INJECT_CHARS = 32 * 1024
MAX_FILE_CHARS = 64 * 1024
MIN_REASON = 10
MAX_REASON = 500
EDIT_SNIPPET_CHARS = 1500      # per old_str/new_str in the audit view (full text stays in the log)
AUDIT_LIST_BUDGET = 16 * 1024  # chars per edit list in the kanban_qa start payload
ENTRY_BUDGET = 8 * 1024        # chars of snippets per log entry; leaves room under the list budget
TICKET_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*/[a-z0-9][a-z0-9_-]*/T\d{3,}$")

NOTES_HEADING = "## QA notes"

TEMPLATE = """---
max_rounds: 3
---
# QA notebook for this board

kb-qa reads this file at the start of every audit. Only standing House rules live here; they are
edited with `kanban_doc(action="edit", name="qa", ticket=..., reason=..., edits=[...])`.
Builder and Reviewer notes live in each epic's epic.md under `## QA notes`, and kb-qa reads only
the notes of the epic it audits.

# House rules
Standards every ticket on this board must meet. Removing or weakening one in the ticket under
review is a P1 finding ("changed the bar to pass").
"""


def qa_path(board: Path) -> Path:
    return Path(board) / FILE_NAME


def history_path(board: Path) -> Path:
    return Path(board) / HISTORY_NAME


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(board: Path) -> dict[str, Any]:
    """Current QA.md as kb-qa receives it (text capped at 32 KB)."""
    p = qa_path(board)
    if not p.is_file():
        return {"path": str(p), "exists": False}
    text = p.read_text(encoding="utf-8")
    out: dict[str, Any] = {
        "path": str(p), "exists": True, "sha256": _sha(text),
        "settings": kb_qa_rounds.board_settings(board),
    }
    if len(text) > MAX_INJECT_CHARS:
        out["text"] = text[:MAX_INJECT_CHARS] + f"\n\n[... truncated: QA.md is {len(text)} chars, only the first {MAX_INJECT_CHARS} are shown ...]\n"
        out["truncated"] = True
    else:
        out["text"] = text
        out["truncated"] = False
    return out


def epic_notes(board: Path, project: str, epic: str) -> dict[str, Any]:
    """Builder and Reviewer notes of one epic: the `## QA notes` section of its epic.md (text capped like QA.md).

    Notes explain intent and trade-offs; they never set standards, so they are not pinned. House rules win.
    """
    p = Path(board) / project / epic / "epic.md"
    if not p.is_file():
        return {"path": str(p), "exists": False, "text": "", "truncated": False}
    lines = p.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index(NOTES_HEADING) + 1
    except ValueError:
        return {"path": str(p), "exists": False, "text": "", "truncated": False}
    end = next((i for i in range(start, len(lines)) if re.match(r"#{1,2}\s", lines[i])), len(lines))
    text = "\n".join(lines[start:end]).strip()
    out: dict[str, Any] = {"path": str(p), "exists": True, "text": text, "truncated": len(text) > MAX_INJECT_CHARS}
    if out["truncated"]:
        out["text"] = text[:MAX_INJECT_CHARS] + f"\n\n[... truncated: QA notes are {len(text)} chars ...]\n"
    return out


def history(board: Path) -> list[dict]:
    p = history_path(board)
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _check_meta(ticket: str, reason: str) -> tuple[str, str]:
    t = str(ticket or "").strip()
    if not TICKET_RE.match(t):
        raise ValueError("QA.md changes must name the ticket they belong to: ticket='<project>/<epic>/T###'.")
    r = str(reason or "").strip()
    if len(r) < MIN_REASON:
        raise ValueError(f"QA.md changes need a reason (at least {MIN_REASON} characters).")
    if len(r) > MAX_REASON:
        raise ValueError(f"QA.md change reasons are at most {MAX_REASON} characters; put detail in the ticket or Case.")
    return t, r


def _log(board: Path, entry: dict) -> None:
    p = history_path(board)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def create(board: Path, content: Optional[str], ticket: str, reason: str, actor: str = "agent") -> dict:
    """Write QA.md once, when it does not exist yet (empty content uses the template)."""
    t, r = _check_meta(ticket, reason)
    p = qa_path(board)
    if p.exists():
        raise ValueError("QA.md already exists: change it with action='edit' (old_str/new_str), not a full write.")
    text = (content or TEMPLATE).strip() + "\n"
    if len(text) > MAX_FILE_CHARS:
        raise ValueError(f"QA.md would be {len(text)} chars; keep it under {MAX_FILE_CHARS}.")
    kb_fs.atomic_write_text(p, text, newline="\n")
    sha = _sha(text)
    _log(board, {"ts": _now(), "actor": actor, "ticket": t, "reason": r, "action": "create",
                 "sha_before": None, "sha_after": sha, "edits": [{"old_str": "", "new_str": text}]})
    return {"action": "create", "path": str(p), "sha256": sha, "size": len(text)}


def edit(board: Path, edits: Any, ticket: str, reason: str, actor: str = "agent") -> dict:
    """Apply old_str -> new_str replacements; each old_str must occur exactly once."""
    t, r = _check_meta(ticket, reason)
    p = qa_path(board)
    if not p.is_file():
        raise FileNotFoundError("QA.md does not exist yet: create it with action='write' (once), then edit.")
    if not isinstance(edits, list) or not edits:
        raise ValueError("edits must be a non-empty list of {old_str, new_str}.")
    before = p.read_text(encoding="utf-8")
    text = before
    clean = []
    for i, e in enumerate(edits):
        if not isinstance(e, dict):
            raise ValueError(f"edits[{i}] must be an object with old_str and new_str")
        old, new = e.get("old_str"), e.get("new_str", "")
        if not isinstance(old, str) or not old:
            raise ValueError(f"edits[{i}].old_str must be non-empty text")
        if not isinstance(new, str):
            raise ValueError(f"edits[{i}].new_str must be text")
        n = text.count(old)
        if n != 1:
            raise ValueError(f"edits[{i}].old_str must occur exactly once in QA.md (found {n}); include more context.")
        text = text.replace(old, new, 1)
        clean.append({"old_str": old, "new_str": new})
    if len(text) > MAX_FILE_CHARS:
        raise ValueError(f"QA.md would be {len(text)} chars; keep it under {MAX_FILE_CHARS}.")
    if text == before:
        raise ValueError("edits change nothing.")
    kb_fs.atomic_write_text(p, text, newline="\n")
    sha = _sha(text)
    _log(board, {"ts": _now(), "actor": actor, "ticket": t, "reason": r, "action": "edit",
                 "sha_before": _sha(before), "sha_after": sha, "edits": clean})
    return {"action": "edit", "path": str(p), "sha256": sha, "size": len(text), "edits": len(clean)}


def _compact(entry: dict) -> dict:
    out = {k: str(entry.get(k) or "")[:200] for k in ("ts", "actor", "ticket", "action", "sha_before", "sha_after")}
    reason = str(entry.get("reason") or "")  # log lines written by hand or by older code are not trusted to be short
    out["reason"] = reason[:MAX_REASON]
    if len(reason) > MAX_REASON:
        out["reason_truncated"] = True
    edits, used = [], 0
    all_edits = entry.get("edits") if isinstance(entry.get("edits"), list) else []
    for e in all_edits:
        if not isinstance(e, dict):  # hand-edited log line: show it, never crash kanban_qa start
            e = {"old_str": "", "new_str": f"[unreadable log item: {str(e)[:200]}]"}
        old, new = str(e.get("old_str") or ""), str(e.get("new_str") or "")
        item = {"old_str": old[:EDIT_SNIPPET_CHARS], "new_str": new[:EDIT_SNIPPET_CHARS]}
        if len(old) > EDIT_SNIPPET_CHARS or len(new) > EDIT_SNIPPET_CHARS:
            item["truncated"] = True
        size = len(item["old_str"]) + len(item["new_str"]) + 64
        if edits and used + size > ENTRY_BUDGET:  # one call with many replacements (C197 F3)
            break
        edits.append(item)
        used += size
    out["edits"] = edits
    if len(edits) < len(all_edits):
        out["edits_omitted"] = len(all_edits) - len(edits)
    return out


def _budgeted(entries: list[dict]) -> list[dict]:
    """Newest first until the char budget is spent, then returned oldest first."""
    picked, used = [], 0
    for e in reversed(entries):
        c = _compact(e)
        size = len(json.dumps(c, ensure_ascii=False))
        if picked and used + size > AUDIT_LIST_BUDGET:
            break
        picked.append(c)
        used += size
    return list(reversed(picked))


def edits_for_audit(board: Path, ticket: str, since: Optional[str]) -> dict[str, Any]:
    """QA.md edits kb-qa should look at: everything since the last audit, and everything by this ticket.

    Compact and size-bounded for the start payload; the full log is in .qa_rules_history.jsonl and /api/qa-rules.
    """
    entries = history(board)
    by_ticket = [e for e in entries if e.get("ticket") == ticket]
    recent = [e for e in entries if since is None or str(e.get("ts") or "") >= since]  # second resolution: include ties
    a, b = _budgeted(recent), _budgeted(by_ticket)
    return {"edits_since_last_audit": a, "edits_by_this_ticket": b,
            "omitted": {"since_last_audit": len(recent) - len(a), "by_this_ticket": len(by_ticket) - len(b)}}


def evidence_cites(sha256: str, evidence_text: str) -> bool:
    return sha256[:12] in (evidence_text or "")
