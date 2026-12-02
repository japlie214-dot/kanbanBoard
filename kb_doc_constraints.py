#!/usr/bin/env python3
"""kb_doc_constraints.py — Collect linked Cases, Tickets, and Epics for SHOW constraint chains."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

MAX_CASES = 6
MAX_TICKETS = 8
CASE_ID_RE = re.compile(r"^[Cc](\d+)$")
TICKET_FILE_RE = re.compile(r"^[Tt](\d+)(?:-|\.md$)")


def _case_sort_num(case_id: str) -> int:
    m = CASE_ID_RE.match(str(case_id or "").strip())
    return int(m.group(1)) if m else -1


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return text.strip()


def _parse_frontmatter(text: str) -> dict[str, Any]:
    """Parse simple YAML-style markdown frontmatter cleanly without third-party yaml deps."""
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    out: dict[str, Any] = {}
    cur_list_key: str | None = None
    for raw_line in parts[1].splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if cur_list_key and re.match(r"^\s*-\s+", line):
            val = re.sub(r"^\s*-\s+", "", line).strip().strip("\"'")
            if isinstance(out.get(cur_list_key), list):
                out[cur_list_key].append(val)
            continue
        cur_list_key = None
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip()
        if not val:
            out[key] = []
            cur_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            out[key] = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()] if inner else []
        else:
            out[key] = val.strip("\"'")
    return out


def _extract_heading_section(body: str, heading: str) -> str:
    m = re.search(rf"^#+\s+{re.escape(heading)}.*?\n(.*?)(?=\n#+\s+|\Z)", body, re.M | re.S | re.I)
    return m.group(1).strip()[:500] if m else ""


def _parse_ticket_ref(ref: str) -> tuple[str, str, str] | None:
    parts = [p.strip() for p in (ref or "").split("/") if p.strip()]
    return (parts[0], parts[1], parts[2]) if len(parts) == 3 else None


def _ticket_matches(path: Path, tid: str) -> bool:
    stem = path.stem
    return stem == tid or stem.startswith(f"{tid}-")


def collect_ticket_evidence(board: Path, project: str, source_tickets: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_epics: set[str] = set()
    pdir = board / project
    for ref in (source_tickets or [])[:MAX_TICKETS]:
        parsed = _parse_ticket_ref(ref)
        if not parsed:
            continue
        proj, epic, tid = parsed
        if proj != project:
            continue
        ep_dir = pdir / epic
        if not ep_dir.is_dir():
            continue
        # Scan all T*.md cleanly and match exact T1 / T1-... without T1 matching T10
        matches = sorted(
            [p for p in ep_dir.glob("T*.md") if _ticket_matches(p, tid)],
            key=lambda p: p.name,
        )
        if not matches:
            # fallback using parse_ticket if filename differs
            for cand in sorted(ep_dir.glob("*.md"), key=lambda p: p.name):
                if cand.name.lower() in ("epic.md", "project.md", "notes.md"):
                    continue
                if _ticket_matches(cand, tid):
                    matches = [cand]
                    break
        if not matches:
            continue
        raw = matches[0].read_text(encoding="utf-8", errors="replace")
        fm = _parse_frontmatter(raw)
        body = _strip_frontmatter(raw)
        entry: dict[str, Any] = {
            "ref": ref,
            "epic": epic,
            "title": str(fm.get("title") or tid),
            "outcome": _extract_heading_section(body, "Outcome"),
            "scope": _extract_heading_section(body, "Scope"),
            "prove": _extract_heading_section(body, "Prove"),
        }
        epic_md = ep_dir / "epic.md"
        if epic not in seen_epics and epic_md.is_file():
            seen_epics.add(epic)
            ebody = _strip_frontmatter(epic_md.read_text(encoding="utf-8", errors="replace"))
            entry["epic_intent"] = ebody[:600]
        out.append(entry)
    return out


def collect_case_evidence(board: Path, project: str, source_tickets: list[str]) -> list[dict[str, Any]]:
    cdir = board / "_cases"
    if not cdir.is_dir():
        return []
    ticket_set = set(source_tickets or [])
    epics = {p[1] for r in ticket_set if (p := _parse_ticket_ref(r))}
    epic_fulls = {f"{project}/{e}" for e in epics}
    scored: list[tuple[int, int, dict[str, Any]]] = []
    # Integer sort descending so C1000 sorts newer than C999; top-level C*.md skips _archived/
    case_files = sorted(
        cdir.glob("C*.md"),
        key=lambda p: (_case_sort_num(p.stem), p.stem),
        reverse=True,
    )
    for f in case_files:
        raw = f.read_text(encoding="utf-8", errors="replace")
        fm = _parse_frontmatter(raw)
        if str(fm.get("status") or "").lower() == "archived":
            continue
        tlist = list(fm.get("tickets") or [])
        proj_match = (
            fm.get("project") == project
            or project in (fm.get("projects") or [])
            or any(t in ticket_set for t in tlist)
        )
        if not proj_match:
            continue
        body = _strip_frontmatter(raw)
        kind = str(fm.get("kind") or "case").lower()
        verdict = str(fm.get("verdict") or "").lower()
        cid = str(fm.get("id") or f.stem)
        title = str(fm.get("title") or cid)
        direct = any(t in ticket_set for t in tlist)
        fm_epics = set(fm.get("epics") or [])
        if fm.get("epic"):
            fm_epics.add(str(fm["epic"]))
        same_epic = bool((epics | epic_fulls) & fm_epics)
        is_fail_signal = (
            kind in ("qa_reject", "fail", "bug")
            or verdict in ("fail", "reject")
            or (kind == "qa" and bool(re.search(r"\b(?:FAIL|REJECTED?|qa_reject|P0|P1)\b", f"{title}\n{body[:500]}")))
        )
        # Prioritize failing QA/bug/constraint cases & directly linked evidence
        score = (10 if direct else (4 if same_epic else 1)) + (6 if is_fail_signal else 2)
        scored.append((score, _case_sort_num(cid), {
            "id": cid,
            "kind": kind,
            "verdict": verdict,
            "title": title,
            "tickets": tlist,
            "summary": body[:700],
        }))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [c for _, _, c in scored[:MAX_CASES]]


def build_constraint_evidence(board: Path, project: str, source_tickets: list[str]) -> dict[str, Any]:
    tickets = collect_ticket_evidence(board, project, source_tickets)
    cases = collect_case_evidence(board, project, source_tickets)
    tensions: list[str] = []
    for c in cases:
        tensions.append(f"[{c['kind']}] {c['title']}: {c['summary'][:220]}")
    for t in tickets:
        if t.get("outcome") or t.get("prove"):
            tensions.append(f"[{t['ref']}] {t['title']} -> {(t.get('prove') or t.get('outcome'))[:220]}")
    return {
        "source_tickets": list(source_tickets or []),
        "tickets": tickets,
        "cases": cases,
        "key_constraints": tensions[:8],
    }
