#!/usr/bin/env python3
"""kb_doc_constraints.py — KanbanBoard v5.4.1 Constraint-Chain Evidence Builder (Python 3.8+ stdlib).

Gathers real engineering constraints ("But X broke -> So we built Y") for `kb-doc SHOW` and `TELL`
from existing KanbanBoard artifacts on disk — including when an agent pre-empted bugs and passed QA
with zero rejection Cases:
  Tier 1 — Linked Cases (`board/_cases/`): `qa_reject` / failing `qa` / `bug` verdicts & Boss discovery notes
  Tier 2 — Pre-Empted `Constraint:` Notes: 1-line rationale in ticket `## Prove` / `## Log` / body
  Tier 3 — Pluto Negative & Boundary Tests: negative assertions in tickets + confined repo test files
  Tier 4 — TELL ADR-lite ("Why Built This Way"): design-constraint bullets extracted from `tell_html`
  Tier 5 — Linked Tickets (`meta.source_tickets`) + Parent `epic.md`
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Optional, Sequence

MAX_TICKETS = 8
MAX_CASES = 6
MAX_PREEMPTED = 8
MAX_PLUTO_TESTS = 8
MAX_TELL_DECISIONS = 6
MAX_EXCERPT_CHARS = 360
MAX_TEST_FILE_BYTES = 128 * 1024

CASE_ID_RE = re.compile(r"^[Cc](\d+)$")
SAFE_PROJ_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

_CONSTRAINT_LINE_RE = re.compile(
    r"^\s*(?:[-*+]\s*)?(?:\*\*)?(?:Constraint|Why|Trade-?off|Avoided|Guardrail|Invariant)\s*:\s*(?:\*\*)?\s*(.+)$",
    re.I,
)

_PLUTO_KEYWORDS_RE = re.compile(
    r"\b(?:pluto|negative|reject(?:s|ed)?|forbid(?:s|den)?|must\s+fail|boundary|tamper|"
    r"traversal|malformed|overflow|stale|invalid|deny|denied|block(?:s|ed)?|corrupt|escape|"
    r"prevent(?:s|ed)?|guard(?:s|ed)?|untrusted|spoof)\b",
    re.I,
)

_TEST_FILE_REF_RE = re.compile(
    r"(?:`|\b)((?:[A-Za-z0-9_.-]+/)*test_[A-Za-z0-9_.-]+\.py|(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:test|spec)\.(?:js|ts|mjs))(?:`|\b)"
)

_PY_TEST_DEF_RE = re.compile(
    r"def\s+(test_[A-Za-z0-9_]+)\s*\([^)]*\)\s*:(?:\s*(?:\"\"\"(.*?)\"\"\"|'''(.*?)'''))?",
    re.S,
)

_JS_TEST_DEF_RE = re.compile(
    r"\b(?:test|it)\s*\(\s*['\"`]([^'\"`]{4,140})['\"`]",
)


def _case_sort_num(case_id: str) -> int:
    m = CASE_ID_RE.match(str(case_id or "").strip())
    return int(m.group(1)) if m else -1


def _strip_frontmatter(text: str) -> str:
    norm = (text or "").replace("\r\n", "\n")
    if norm.startswith("---\n"):
        end = norm.find("\n---\n", 4)
        if end != -1:
            return norm[end + 5 :].strip()
    if norm.startswith("---"):
        parts = norm.split("---", 2)
        if len(parts) == 3:
            return parts[2].strip()
    return norm.strip()


def _parse_frontmatter(text: str) -> dict[str, Any]:
    """Parse simple YAML-style markdown frontmatter (scalars, inline lists, and block lists) without PyYAML."""
    norm = (text or "").replace("\r\n", "\n")
    if not norm.startswith("---"):
        return {}
    parts = norm.split("---", 2)
    if len(parts) < 3:
        return {}
    out: dict[str, Any] = {}
    cur_list_key: Optional[str] = None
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


def _clip(text: str, limit: int = MAX_EXCERPT_CHARS) -> str:
    s = re.sub(r"\s+", " ", (text or "").strip())
    if len(s) <= limit:
        return s
    return s[: max(0, limit - 3)].rstrip() + "..."


def _strip_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html.unescape(txt)).strip()


def _extract_heading_section(body: str, heading: str) -> str:
    m = re.search(rf"^#+\s+{re.escape(heading)}.*?\n(.*?)(?=\n#+\s+|\Z)", body or "", re.M | re.S | re.I)
    return m.group(1).strip()[:500] if m else ""


def _parse_ticket_ref(ref: str) -> tuple[str, str, str] | None:
    parts = [p.strip() for p in str(ref or "").replace("\\", "/").split("/") if p.strip()]
    if len(parts) != 3:
        return None
    if any(p in (".", "..") or ".." in p for p in parts):
        return None
    return (parts[0], parts[1], parts[2])


def _ticket_matches(path: Path, tid: str) -> bool:
    stem = path.stem
    return stem == tid or stem.startswith(f"{tid}-")


def _is_confined_to(child: Path, parent: Path) -> bool:
    try:
        child_r = child.resolve()
        parent_r = parent.resolve()
        child_r.relative_to(parent_r)
        return True
    except (OSError, ValueError):
        return False


def _resolve_project_repo_root(board: Path, project: str, repo_root: Optional[Path]) -> Optional[Path]:
    if repo_root is not None:
        try:
            rp = Path(repo_root).resolve()
            if rp.is_dir():
                return rp
        except OSError:
            return None
    if not project or not SAFE_PROJ_RE.match(project):
        return None
    proj_md = Path(board) / project / "project.md"
    if not proj_md.is_file():
        return None
    try:
        meta = _parse_frontmatter(proj_md.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return None
    for key in ("repo_path", "repo_root", "path", "repo"):
        val = str(meta.get(key) or "").strip()
        if not val or val.startswith("http://") or val.startswith("https://"):
            continue
        try:
            cand = Path(val).expanduser().resolve()
            if cand.is_dir():
                return cand
        except OSError:
            continue
    return None


def _extract_preempted_from_body(ref: str, body: str) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw_line in (body or "").splitlines():
        m = _CONSTRAINT_LINE_RE.match(raw_line)
        if not m:
            continue
        cleaned = _clip(m.group(1), 240)
        if len(cleaned) < 8:
            continue
        key = cleaned.lower()
        if key in seen:
            continue
        seen.add(key)
        kind_m = re.match(r"^\s*(?:[-*+]\s*)?(?:\*\*)?([A-Za-z-]+)\s*:", raw_line)
        kind = kind_m.group(1).lower() if kind_m else "constraint"
        out.append({"ref": ref, "kind": kind, "text": cleaned})
    return out


def _extract_pluto_from_ticket(ref: str, body: str) -> tuple[list[dict[str, str]], list[str]]:
    """Extract negative/Pluto test bullets from ticket body + referenced test file paths."""
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    sec_m = re.findall(
        r"##\s*(?:Prove|Tests?|Verification|Acceptance|Log)[^\n]*\n(.*?)(?=\n##\s|\Z)",
        body or "",
        re.I | re.S,
    )
    chunks = sec_m if sec_m else [body or ""]
    for chunk in chunks:
        for raw_line in chunk.splitlines():
            ln = raw_line.strip()
            if not ln or ln.startswith("#"):
                continue
            if _CONSTRAINT_LINE_RE.match(ln):
                continue
            if _PLUTO_KEYWORDS_RE.search(ln):
                cleaned = _clip(re.sub(r"^[-*+]\s*(\[[ xX]\]\s*)?", "", ln), 220)
                key = cleaned.lower()
                if len(cleaned) >= 10 and key not in seen:
                    seen.add(key)
                    found.append({"source": ref, "name": "ticket_prove", "detail": cleaned})

    referenced_files: list[str] = []
    for fm in _TEST_FILE_REF_RE.finditer(body or ""):
        rel = fm.group(1).strip().replace("\\", "/")
        if rel not in referenced_files:
            referenced_files.append(rel)
    return found, referenced_files


def _mine_pluto_from_repo_test_file(repo_root: Path, rel_path: str) -> list[dict[str, str]]:
    """Safely mine negative/Pluto test functions from a test file strictly confined inside repo_root."""
    norm = str(rel_path or "").strip().replace("\\", "/")
    if not norm or norm.startswith("/") or ".." in norm.split("/"):
        return []
    cand = repo_root / norm
    if not _is_confined_to(cand, repo_root) or not cand.is_file():
        return []
    try:
        if cand.stat().st_size > MAX_TEST_FILE_BYTES:
            return []
        raw = cand.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []

    out: list[dict[str, str]] = []
    if cand.suffix == ".py":
        for m in _PY_TEST_DEF_RE.finditer(raw):
            name = m.group(1)
            doc = (m.group(2) or m.group(3) or "").strip()
            if _PLUTO_KEYWORDS_RE.search(f"{name} {doc}"):
                out.append({"source": norm, "name": name, "detail": _clip(doc or name.replace("_", " "), 220)})
    else:
        for m in _JS_TEST_DEF_RE.finditer(raw):
            desc = m.group(1).strip()
            if _PLUTO_KEYWORDS_RE.search(desc):
                out.append({"source": norm, "name": "js_test", "detail": _clip(desc, 220)})
    return out


def extract_tell_decisions(tell_html: str) -> list[str]:
    """Extract ADR-lite 'Why Built This Way' / 'Design Constraints' bullets from TELL HTML."""
    if not tell_html:
        return []
    m = re.search(
        r"<h[2-4][^>]*>\s*(?:Why\s+Built\s+This\s+Way|Design\s+Constraints|Architectural\s+Decisions|Rejected\s+Alternatives)\s*</h[2-4]>(.*?)(?:<h[2-4][^>]*>|\Z)",
        tell_html,
        re.I | re.S,
    )
    if not m:
        return []
    block = m.group(1)
    items = re.findall(r"<li[^>]*>(.*?)</li>", block, re.I | re.S)
    if not items:
        items = re.findall(r"<p[^>]*>(.*?)</p>", block, re.I | re.S)
    out: list[str] = []
    seen: set[str] = set()
    for it in items:
        txt = _clip(_strip_html(it), 260)
        if len(txt) < 10:
            continue
        k = txt.lower()
        if k not in seen:
            seen.add(k)
            out.append(txt)
        if len(out) >= MAX_TELL_DECISIONS:
            break
    return out


def _collect_ticket_records(board: Path, project: str, source_tickets: Sequence[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    """Load ticket records alongside raw bodies for pre-empted/Pluto mining, without prefix collisions."""
    records: list[dict[str, Any]] = []
    seen_epics: dict[str, dict[str, str]] = {}
    epics_order: list[str] = []
    bpath = Path(board)
    if not project or not SAFE_PROJ_RE.match(project) or not bpath.is_dir():
        return [], [], []
    pdir = bpath / project
    if not pdir.is_dir():
        return [], [], []

    for ref in list(source_tickets or [])[:MAX_TICKETS]:
        parsed = _parse_ticket_ref(ref)
        if not parsed:
            continue
        proj, epic, tid = parsed
        if proj != project:
            continue
        ep_dir = pdir / epic
        if not ep_dir.is_dir():
            continue
        matches = sorted(
            [p for p in ep_dir.glob("T*.md") if _ticket_matches(p, tid)],
            key=lambda p: p.name,
        )
        if not matches:
            for cand in sorted(ep_dir.glob("*.md"), key=lambda p: p.name):
                if cand.name.lower() in ("epic.md", "project.md", "notes.md"):
                    continue
                if _ticket_matches(cand, tid):
                    matches = [cand]
                    break
        if not matches:
            continue
        try:
            raw = matches[0].read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        fm = _parse_frontmatter(raw)
        body = _strip_frontmatter(raw)
        acc_m = re.search(r"##\s*(?:Acceptance|Prove|Scope)[^\n]*\n(.*?)(?:\n##\s|\Z)", body, re.I | re.S)
        excerpt = _clip(acc_m.group(1) if acc_m else body, 280)
        entry: dict[str, Any] = {
            "ref": f"{proj}/{epic}/{tid}",
            "epic": epic,
            "title": str(fm.get("title") or tid),
            "status": str(fm.get("status") or ""),
            "outcome": _extract_heading_section(body, "Outcome"),
            "scope": _extract_heading_section(body, "Scope"),
            "prove": _extract_heading_section(body, "Prove"),
            "excerpt": excerpt,
            "_body": body,
        }
        epic_md = ep_dir / "epic.md"
        if epic not in seen_epics:
            epics_order.append(epic)
            if epic_md.is_file():
                try:
                    eraw = epic_md.read_text(encoding="utf-8", errors="replace")
                    efm = _parse_frontmatter(eraw)
                    ebody = _strip_frontmatter(eraw)
                    entry["epic_intent"] = ebody[:600]
                    seen_epics[epic] = {
                        "epic": epic,
                        "summary": str(efm.get("summary") or ""),
                        "body": _clip(ebody, 300),
                    }
                except OSError:
                    seen_epics[epic] = {"epic": epic, "summary": "", "body": ""}
        records.append(entry)
    epic_docs = [seen_epics[e] for e in epics_order if e in seen_epics and (seen_epics[e].get("summary") or seen_epics[e].get("body"))]
    return records, epic_docs, epics_order


def collect_ticket_evidence(board: Path, project: str, source_tickets: Sequence[str]) -> list[dict[str, Any]]:
    records, _, _ = _collect_ticket_records(board, project, source_tickets)
    for rec in records:
        rec.pop("_body", None)
    return records


def collect_case_evidence(board: Path, project: str, source_tickets: Sequence[str]) -> list[dict[str, Any]]:
    cdir = Path(board) / "_cases"
    if not cdir.is_dir():
        return []
    ticket_set = {str(r).strip() for r in (source_tickets or []) if str(r).strip()}
    epics = {p[1] for r in ticket_set if (p := _parse_ticket_ref(r))}
    epic_fulls = {f"{project}/{e}" for e in epics}
    scored: list[tuple[int, int, dict[str, Any]]] = []
    case_files = sorted(
        cdir.glob("C*.md"),
        key=lambda p: (_case_sort_num(p.stem), p.stem),
        reverse=True,
    )
    for f in case_files:
        try:
            raw = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        fm = _parse_frontmatter(raw)
        if str(fm.get("status") or "").lower() == "archived":
            continue
        tlist = list(fm.get("tickets") or [])
        proj_match = (
            (project and fm.get("project") == project)
            or (project and project in (fm.get("projects") or []))
            or any(t in ticket_set for t in tlist)
        )
        if not proj_match:
            continue
        body = _strip_frontmatter(raw)
        kind = str(fm.get("kind") or fm.get("type") or "case").lower()
        verdict = str(fm.get("verdict") or "").lower()
        cid = str(fm.get("id") or f.stem.split("-", 1)[0])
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
        score = (10 if direct else (4 if same_epic else 1)) + (6 if is_fail_signal else 2)
        scored.append((score, _case_sort_num(cid), {
            "id": cid,
            "kind": kind,
            "verdict": verdict,
            "title": title,
            "tickets": tlist,
            "summary": body[:700],
            "excerpt": _clip(body, MAX_EXCERPT_CHARS),
        }))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [c for _, _, c in scored[:MAX_CASES]]


def build_constraint_evidence(
    board: Path,
    project: str,
    source_tickets: Sequence[str],
    tell_html: str = "",
    repo_root: Optional[Path] = None,
) -> dict[str, Any]:
    """Assemble 5-tier constraint evidence (Cases -> Pre-Empted -> Pluto Tests -> TELL ADR -> Tickets/Epics)."""
    refs = list(dict.fromkeys(str(t).strip() for t in (source_tickets or []) if str(t).strip()))
    records, epic_docs, _ = _collect_ticket_records(board, project, refs)
    preempted: list[dict[str, str]] = []
    pluto_tests: list[dict[str, str]] = []
    referenced_test_files: list[str] = []
    tickets: list[dict[str, Any]] = []

    for rec in records:
        body = rec.pop("_body", "")
        tickets.append(rec)
        preempted.extend(_extract_preempted_from_body(rec["ref"], body))
        t_pluto, t_files = _extract_pluto_from_ticket(rec["ref"], body)
        pluto_tests.extend(t_pluto)
        for tf in t_files:
            if tf not in referenced_test_files:
                referenced_test_files.append(tf)

    resolved_repo = _resolve_project_repo_root(Path(board), project, repo_root)
    if resolved_repo is not None and referenced_test_files:
        seen_keys = {(p["source"], p["name"], p["detail"].lower()) for p in pluto_tests}
        for rel in referenced_test_files[:6]:
            for item in _mine_pluto_from_repo_test_file(resolved_repo, rel):
                k = (item["source"], item["name"], item["detail"].lower())
                if k not in seen_keys:
                    seen_keys.add(k)
                    pluto_tests.append(item)

    preempted = preempted[:MAX_PREEMPTED]
    pluto_tests = pluto_tests[:MAX_PLUTO_TESTS]
    cases = collect_case_evidence(board, project, refs)
    tell_decisions = extract_tell_decisions(tell_html)

    if cases:
        tier = "cases"
    elif preempted:
        tier = "preempted"
    elif pluto_tests:
        tier = "pluto_tests"
    elif tell_decisions:
        tier = "tell_decisions"
    elif tickets or epic_docs:
        tier = "tickets_only"
    else:
        tier = "inferred"

    tensions: list[str] = []
    for c in cases:
        tensions.append(f"[{c['kind']}] {c['title']}: {c['summary'][:220]}")
    for p in preempted:
        tensions.append(f"[{p['kind']}] {p['ref']}: {p['text'][:220]}")
    for pt in pluto_tests:
        tensions.append(f"[pluto:{pt['name']}] {pt['detail'][:220]}")
    for td in tell_decisions:
        tensions.append(f"[tell_decision] {td[:220]}")
    for t in tickets:
        if t.get("outcome") or t.get("prove"):
            tensions.append(f"[{t['ref']}] {t['title']} -> {(t.get('prove') or t.get('outcome'))[:220]}")

    return {
        "evidence_tier": tier,
        "source_tickets": refs,
        "cases": cases,
        "preempted_constraints": preempted,
        "pluto_tests": pluto_tests,
        "tell_decisions": tell_decisions,
        "tickets": tickets,
        "epics": epic_docs,
        "key_constraints": tensions[:8],
        "has_recorded_constraints": bool(cases or preempted or pluto_tests or tell_decisions or tickets or epic_docs),
    }
