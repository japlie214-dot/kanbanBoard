"""kb_qa_findings.py - Structured QA findings for kanban_qa approve/reject (v5.6 T001).

A finding is one problem kb-qa found, with enough detail for the worker to act
on it and for metrics to count it:

    {"id": "F1", "severity": "P1", "category": "correctness",
     "file": "kb.py", "line": 1902, "summary": "...",
     "failure_scenario": "input -> wrong result", "pre_existing": false,
     "group": "optional-pattern-key"}

Rules enforced by the server:
- reject needs at least one *blocking* finding (P0/P1, not pre_existing);
- approve may not carry a blocking finding.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, Optional

SEVERITIES = ("P0", "P1", "P2")
BLOCKING_SEVERITIES = ("P0", "P1")
CATEGORIES = ("correctness", "security", "outcome", "test-fidelity", "regression", "standards")
ID_RE = re.compile(r"^F[1-9][0-9]{0,3}$")
GROUP_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
MAX_FINDINGS = 50
MAX_SUMMARY = 200
MAX_SCENARIO = 500
MIN_SCENARIO = 10

SCHEMA_HINT = (
    "findings: list of {id 'F1'.., severity P0|P1|P2, category "
    + "|".join(CATEGORIES)
    + ", file, line (int, 0 = whole file), summary (<=200 chars), failure_scenario "
    "(concrete input -> wrong result), pre_existing (bool, default false), group (optional pattern key)}. "
    "reject needs >=1 P0/P1 finding that is not pre_existing; approve may carry only P2 or pre_existing findings."
)


def _err(i: int, field: str, msg: str) -> ValueError:
    return ValueError(f"findings[{i}].{field}: {msg}")


def validate_findings(raw: Any) -> list[dict]:
    """Return normalised findings or raise ValueError naming the item and field at fault."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("findings must be a list of objects")
    if len(raw) > MAX_FINDINGS:
        raise ValueError(f"findings: at most {MAX_FINDINGS} items (got {len(raw)}); group repeats with 'group'")
    out: list[dict] = []
    seen: set[str] = set()
    for i, f in enumerate(raw):
        if not isinstance(f, dict):
            raise ValueError(f"findings[{i}]: must be an object")
        fid = str(f.get("id") or "").strip()
        if not ID_RE.match(fid):
            raise _err(i, "id", "must look like F1, F2, ...")
        if fid in seen:
            raise _err(i, "id", f"duplicate id {fid}")
        seen.add(fid)
        sev = str(f.get("severity") or "").strip().upper()
        if sev not in SEVERITIES:
            raise _err(i, "severity", f"must be one of {', '.join(SEVERITIES)}")
        cat = str(f.get("category") or "").strip().lower()
        if cat not in CATEGORIES:
            raise _err(i, "category", f"must be one of {', '.join(CATEGORIES)}")
        path = str(f.get("file") or "").strip().replace("\\", "/")
        if not path:
            raise _err(i, "file", "required (repo-relative path)")
        line = f.get("line", 0)
        if isinstance(line, bool) or not isinstance(line, int) or line < 0:
            raise _err(i, "line", "must be an integer >= 0 (0 = whole file)")
        summary = str(f.get("summary") or "").strip()
        if not summary:
            raise _err(i, "summary", "required")
        if len(summary) > MAX_SUMMARY:
            raise _err(i, "summary", f"at most {MAX_SUMMARY} characters")
        scenario = str(f.get("failure_scenario") or "").strip()
        if len(scenario) < MIN_SCENARIO:
            raise _err(i, "failure_scenario", f"describe a concrete input and wrong result (>= {MIN_SCENARIO} chars)")
        if len(scenario) > MAX_SCENARIO:
            raise _err(i, "failure_scenario", f"at most {MAX_SCENARIO} characters")
        pre = f.get("pre_existing", False)
        if not isinstance(pre, bool):
            raise _err(i, "pre_existing", "must be true or false")
        group = f.get("group")
        if group is not None:
            group = str(group).strip().lower()
            if group and not GROUP_RE.match(group):
                raise _err(i, "group", "lowercase letters, digits and dashes, <= 48 chars")
        item = {
            "id": fid, "severity": sev, "category": cat, "file": path, "line": line,
            "summary": summary, "failure_scenario": scenario, "pre_existing": pre,
        }
        if group:
            item["group"] = group
        out.append(item)
    return out


def blocking(findings: Iterable[dict]) -> list[dict]:
    return [f for f in findings if f["severity"] in BLOCKING_SEVERITIES and not f["pre_existing"]]


def check_verdict(verdict: str, findings: list[dict]) -> None:
    """Raise ValueError when the verdict contradicts the findings."""
    block = blocking(findings)
    if verdict == "reject" and not block:
        raise ValueError(
            "QA rejection needs at least one blocking finding (P0/P1, not pre_existing). "
            "Nothing here blocks done: approve with the P2 findings as notes instead."
        )
    if verdict == "approve" and block:
        ids = ", ".join(f["id"] for f in block)
        raise ValueError(f"QA approval cannot carry blocking findings ({ids}); reject instead or mark them pre_existing.")


def render_section(round_no: int, verdict: str, findings: list[dict]) -> str:
    """Markdown block appended to the ticket body so the worker sees exactly what to fix."""
    head = f"## QA Findings (round {round_no}: {verdict})"
    if not findings:
        return f"{head}\nNo findings.\n"
    rows = ["| ID | Sev | Category | Where | Finding | Failure scenario | Pre-existing |",
            "|---|---|---|---|---|---|---|"]
    for f in findings:
        where = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
        cells = [f["id"] + (f" ({f['group']})" if f.get("group") else ""), f["severity"], f["category"], where,
                 f["summary"], f["failure_scenario"], "yes" if f["pre_existing"] else "no"]
        rows.append("| " + " | ".join(c.replace("|", "\\|").replace("\r", " ").replace("\n", " ") for c in cells) + " |")
    return head + "\n" + "\n".join(rows) + "\n"


def missing_in_evidence(findings: list[dict], evidence_text: str) -> list[str]:
    return [f["id"] for f in findings
            if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(f['id'])}(?![A-Za-z0-9_])", evidence_text)]


def is_qa_verdict(e: dict, qa_actor: str = "kb-qa") -> Optional[str]:
    """'approve' / 'reject' if a history entry is a kb-qa verdict, else None.

    Entries written since 5.6 carry an explicit "verdict". Older entries are
    recognised by what only a QA verdict produces: verify -> done by kb-qa, or
    verify -> build with the "[QA REJECTED]" note. A worker moving a ticket out
    of verify (to build or blocked) is never a verdict, even if an old entry
    logged it under the kb-qa name.
    """
    v = e.get("verdict")
    if v in ("approve", "reject"):
        return v
    if e.get("actor") != qa_actor or e.get("from") != "verify":
        return None
    if e.get("to") == "done":
        return "approve"
    if e.get("to") == "build" and str(e.get("note") or "").startswith("[QA REJECTED]"):
        return "reject"
    return None


def next_round(history: Iterable[dict], qa_actor: str = "kb-qa") -> int:
    """1 + number of kb-qa verdicts already recorded for the ticket."""
    return 1 + sum(1 for e in history if is_qa_verdict(e, qa_actor))


def deprecation_note(findings: Optional[list]) -> str:
    if findings is None:
        return "findings omitted: deprecated in 5.6, required from 5.7. " + SCHEMA_HINT
    return ""
