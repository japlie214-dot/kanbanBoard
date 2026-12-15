#!/usr/bin/env python3
"""kb_epic.py — KanbanBoard v5.1.0 First-Class Epics engine (Python 3.8+ stdlib).

Preserves the canonical `project > epic > ticket` hierarchy (`board/<project>/<epic>/epic.md`)
while providing:
  - Zero-friction inline `epic.md` creation with a concrete outcome (`epic_summary`) on `api_create`
  - Closeable epic lifecycle (`state: active | completed`) blocking writes to completed epics
  - `epic_complete_candidate` detection when every ticket in an active epic reaches `done`
  - `api_rehome` hygiene guard ensuring destination epics are active and always have `epic.md`
  - Structured Web App & MCP payload (`list_epics`)

Note: No banned epic slugs and no ticket-count bloat nudges (T999 is the literal limit).
"""
from __future__ import annotations
import kb_fs

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SLUG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$")
_TICKET_FILE_RE = re.compile(r"^T(\d{3,4})[-_].*\.md$|^T(\d{3,4})\.md$", re.I)
_PLACEHOLDER_RE = re.compile(r"^(milestone\s+for\s+|\(not written yet)", re.I)  # v571 T006 wording too
MIN_EPIC_SUMMARY_CHARS = 12


def validate_slug(value: str, label: str = "slug") -> str:
    if not isinstance(value, str) or not _SLUG_RE.match(value.strip()) or ".." in value:
        raise ValueError(f"Invalid {label}: {value!r}")
    return value.strip()


def split_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    """Minimal YAML-subset frontmatter parser matching kb.py conventions."""
    norm = (text or "").replace("\r\n", "\n")
    if not norm.startswith("---\n"):
        return {}, norm
    end = norm.find("\n---\n", 4)
    if end == -1:
        if norm.endswith("\n---"):
            end = len(norm) - 4
            body = ""
        else:
            return {}, norm
    else:
        body = norm[end + 5 :]
    raw_fm = norm[4:end]
    meta: Dict[str, str] = {}
    for line in raw_fm.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key:
            meta[key] = val
    return meta, body


def render_frontmatter(meta: Dict[str, str], body: str) -> str:
    order = ["name", "state", "summary", "repo"]
    lines = ["---"]
    seen = set()
    for k in order:
        if k in meta:
            lines.append(f"{k}: {meta[k]}")
            seen.add(k)
    for k, v in meta.items():
        if k not in seen:
            lines.append(f"{k}: {v}")
    lines.append("---")
    body_clean = (body or "").lstrip("\n")
    if body_clean:
        return "\n".join(lines) + "\n\n" + body_clean.rstrip() + "\n"
    return "\n".join(lines) + "\n"


def is_placeholder_summary(epic: str, summary: Optional[str]) -> bool:
    s = (summary or "").strip()
    if len(s) < MIN_EPIC_SUMMARY_CHARS:
        return True
    if _PLACEHOLDER_RE.match(s):
        return True
    if s.lower() == epic.strip().lower():
        return True
    return False


def epic_md_path(board: Path, project: str, epic: str) -> Path:
    proj = validate_slug(project, "project")
    ep = validate_slug(epic, "epic")
    return Path(board).resolve() / proj / ep / "epic.md"


def read_epic_meta(board: Path, project: str, epic: str) -> Tuple[Optional[Dict[str, str]], str]:
    p = epic_md_path(board, project, epic)
    if not p.is_file():
        return None, ""
    return split_frontmatter(p.read_text(encoding="utf-8"))


def ensure_epic_ready_for_write(
    board: Path,
    project: str,
    epic: str,
    epic_summary: Optional[str] = None,
    epic_body: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate epic state before creating a ticket; create `epic.md` inline if brand new.

    - Existing `completed` epic -> raises PermissionError.
    - Existing `active` epic -> allowed as-is (optionally enriches placeholder summary if provided).
    - Brand-new epic -> requires a concrete `epic_summary` (>= 12 chars, non-placeholder) and writes `epic.md` inline.
    """
    proj = validate_slug(project, "project")
    ep = validate_slug(epic, "epic")
    p = epic_md_path(board, proj, ep)

    if p.is_file():
        meta, body = split_frontmatter(p.read_text(encoding="utf-8"))
        state = str(meta.get("state") or "active").strip().lower()
        if state == "completed":
            raise PermissionError(
                f"Epic '{proj}/{ep}' is completed. Open a new epic for follow-up work "
                f"or reopen it via kanban_project(action='epic_reopen', project='{proj}', epic='{ep}')."
            )
        updated = False
        if epic_summary and not is_placeholder_summary(ep, epic_summary) and is_placeholder_summary(ep, meta.get("summary")):
            meta["summary"] = epic_summary.strip()
            updated = True
        if epic_body and not body.strip():
            body = epic_body.strip()
            updated = True
        if updated:
            kb_fs.atomic_write_text(p, render_frontmatter(meta, body), newline="\n")
        return {"created": False, "epic": ep, "state": state}

    # Brand-new epic: require a concrete outcome summary
    if is_placeholder_summary(ep, epic_summary):
        raise ValueError(
            f"Creating new epic '{proj}/{ep}' requires a concrete 1-line `epic_summary` "
            f"(>= {MIN_EPIC_SUMMARY_CHARS} chars stating what ships when this epic is done)."
        )
    p.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "name": ep,
        "state": "active",
        "summary": str(epic_summary).strip(),
        "repo": ".",
    }
    kb_fs.atomic_write_text(p, render_frontmatter(meta, (epic_body or "").strip()), newline="\n")
    return {"created": True, "epic": ep, "state": "active"}


def ensure_rehome_epic_allowed(
    board: Path,
    project: str,
    target_epic: str,
    epic_summary: Optional[str] = None,
    epic_body: Optional[str] = None,
) -> Dict[str, Any]:
    """Guard `api_rehome`: block moving into a `completed` epic and ensure `epic.md` exists."""
    proj = validate_slug(project, "project")
    ep = validate_slug(target_epic, "epic")
    p = epic_md_path(board, proj, ep)
    if p.is_file():
        meta, _ = split_frontmatter(p.read_text(encoding="utf-8"))
        state = str(meta.get("state") or "active").strip().lower()
        if state == "completed":
            raise PermissionError(
                f"Cannot rehome into completed epic '{proj}/{ep}'. "
                f"Choose an active epic or reopen it first."
            )
        return {"created": False, "epic": ep, "state": state}

    summary = (epic_summary or "").strip()
    if is_placeholder_summary(ep, summary):
        summary = f"Feature work grouped under {ep}"
    p.parent.mkdir(parents=True, exist_ok=True)
    meta = {"name": ep, "state": "active", "summary": summary, "repo": "."}
    kb_fs.atomic_write_text(p, render_frontmatter(meta, (epic_body or "").strip()), newline="\n")
    return {"created": True, "epic": ep, "state": "active"}


def set_epic_state(board: Path, project: str, epic: str, state: str) -> Dict[str, Any]:
    """Transition an epic's `state` in `epic.md` between `active` and `completed`."""
    proj = validate_slug(project, "project")
    ep = validate_slug(epic, "epic")
    new_state = str(state or "").strip().lower()
    if new_state not in ("active", "completed"):
        raise ValueError(f"Invalid epic state: {state!r}. Must be 'active' or 'completed'.")

    p = epic_md_path(board, proj, ep)
    if not p.parent.is_dir():
        raise FileNotFoundError(f"Epic directory not found: {proj}/{ep}")

    if p.is_file():
        meta, body = split_frontmatter(p.read_text(encoding="utf-8"))
    else:
        meta, body = {"name": ep, "summary": f"Feature work for {ep}", "repo": "."}, ""

    old_state = str(meta.get("state") or "active").strip().lower()
    meta["name"] = meta.get("name") or ep
    meta["state"] = new_state
    kb_fs.atomic_write_text(p, render_frontmatter(meta, body), newline="\n")
    return {
        "ok": True,
        "project": proj,
        "epic": ep,
        "previous_state": old_state,
        "state": new_state,
    }


def _scan_epic_tickets(epic_dir: Path, project: str, epic: str) -> Tuple[Dict[str, int], List[str]]:
    counts = {"total": 0, "backlog": 0, "build": 0, "verify": 0, "done": 0, "blocked": 0}
    refs: List[str] = []
    if not epic_dir.is_dir():
        return counts, refs
    for f in sorted(epic_dir.iterdir()):
        if not f.is_file() or f.name == "epic.md":
            continue
        m = _TICKET_FILE_RE.match(f.name)
        if not m:
            continue
        num = m.group(1) or m.group(2)
        tid = f"T{num}"
        refs.append(f"{project}/{epic}/{tid}")
        meta, _ = split_frontmatter(f.read_text(encoding="utf-8"))
        st = str(meta.get("status") or "backlog").strip().lower()
        counts["total"] += 1
        if st in counts:
            counts[st] += 1
        else:
            counts["backlog"] += 1
    return counts, refs


def check_epic_complete_candidate(board: Path, project: str, epic: str) -> Optional[Dict[str, Any]]:
    """Return candidate dict when an active epic has >= 1 ticket and all tickets are `done`."""
    proj = validate_slug(project, "project")
    ep = validate_slug(epic, "epic")
    meta, _ = read_epic_meta(board, proj, ep)
    state = str((meta or {}).get("state") or "active").strip().lower()
    if state != "active":
        return None
    counts, _ = _scan_epic_tickets(Path(board).resolve() / proj / ep, proj, ep)
    if counts["total"] > 0 and counts["done"] == counts["total"]:
        return {"project": proj, "epic": ep, "done_count": counts["done"]}
    return None


def list_epics(board: Path, project: str) -> Dict[str, Any]:
    """Return all epics for a project with counts, state, summary, body, and ticket_refs."""
    proj = validate_slug(project, "project")
    proj_dir = Path(board).resolve() / proj
    if not proj_dir.is_dir():
        return {"ok": True, "project": proj, "epics": [], "active_count": 0, "completed_count": 0}

    skip_dirs = {"identity", "doc", ".snapshots"}
    epics: List[Dict[str, Any]] = []
    for child in sorted(proj_dir.iterdir()):
        if not child.is_dir() or child.name.startswith((".", "_")) or child.name in skip_dirs:
            continue
        ep = child.name
        meta, body = read_epic_meta(board, proj, ep)
        counts, refs = _scan_epic_tickets(child, proj, ep)
        if meta is None and counts["total"] == 0:
            continue
        state = str((meta or {}).get("state") or "active").strip().lower()
        if state not in ("active", "completed"):
            state = "active"
        summary = str((meta or {}).get("summary") or "").strip()
        epics.append({
            "slug": ep,
            "name": str((meta or {}).get("name") or ep),
            "state": state,
            "summary": summary,
            "body": body.strip(),
            "counts": counts,
            "ticket_refs": refs,
            "complete_candidate": bool(state == "active" and counts["total"] > 0 and counts["done"] == counts["total"]),
        })

    epics.sort(key=lambda e: (0 if e["state"] == "active" else 1, e["slug"].lower()))
    active_count = sum(1 for e in epics if e["state"] == "active")
    completed_count = sum(1 for e in epics if e["state"] == "completed")
    return {
        "ok": True,
        "project": proj,
        "epics": epics,
        "active_count": active_count,
        "completed_count": completed_count,
    }
