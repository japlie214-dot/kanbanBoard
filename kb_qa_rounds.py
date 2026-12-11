"""kb_qa_rounds.py - Delta re-review support for kb-qa (v5.6 T003).

Each move to verify records a fingerprint (sha256 prefix) of every file the
ticket declares. From round 2 on, `round_context` compares the latest verify
snapshot with the one the previous QA verdict reviewed, so kb-qa can re-check
its earlier findings and review only what changed since.

The round cap: a rejection on round `max_rounds` (board QA.md frontmatter,
default 3) does not loop back to build; the ticket is parked as blocked with
`arbiter_required`, for the automated arbiter (T009).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Iterable, Optional

import kb_qa_findings

DEFAULT_MAX_ROUNDS = 3
MIN_MAX_ROUNDS, MAX_MAX_ROUNDS = 1, 20
MISSING = "missing"
OUTSIDE = "outside-workspace"

REVIEW_GUIDANCE = (
    "Round {round}: first rule on every previous finding (resolved / still open / withdrawn, with evidence), "
    "then review only the files in changed_since_last_round. Code untouched since the last round is out of scope "
    "unless a change breaks it; a new finding there must be marked pre_existing or explained. For every P0/P1, "
    "search the whole diff for the same mistake and report all instances under one 'group'."
)
CAP_GUIDANCE = (
    "This is the cap round (round {max_rounds} of max_rounds={max_rounds}). Rejecting now parks the ticket as blocked "
    "for the arbiter instead of returning it to build; the reject note must include an 'Intent:' line saying "
    "whether the diff still does what ## Outcome says."
)
PAST_CAP_GUIDANCE = (
    "This ticket is past the round cap (round {round} of max_rounds={max_rounds}); it should be decided by the "
    "arbiter. Any rejection parks it as blocked again and needs an 'Intent:' line."
)


def snapshot(ws_root: Path, files: Iterable[str]) -> dict[str, str]:
    """{repo-relative path: sha256[:16] | 'missing'} for the ticket's declared files."""
    out: dict[str, str] = {}
    root = Path(ws_root).resolve()
    for rel in sorted({str(f).strip().replace("\\", "/") for f in files if str(f).strip()}):
        try:
            p = (root / rel).resolve()
        except (OSError, ValueError):
            out[rel] = MISSING
            continue
        if not p.is_relative_to(root):
            out[rel] = OUTSIDE  # '..' or absolute path: never read files outside the workspace
            continue
        try:
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.is_file() else MISSING
        except (OSError, ValueError):
            out[rel] = MISSING
    return out


def _verify_snapshots(history: list[dict]) -> list[tuple[int, dict]]:
    return [(i, e["file_hashes"]) for i, e in enumerate(history)
            if e.get("to") == "verify" and isinstance(e.get("file_hashes"), dict)]


def round_context(history: list[dict]) -> dict[str, Any]:
    """What changed since the previous QA verdict, and what that verdict found."""
    verdicts = [(i, e) for i, e in enumerate(history) if kb_qa_findings.is_qa_verdict(e)]
    ctx: dict[str, Any] = {"round": len(verdicts) + 1}
    if not verdicts:
        return ctx
    last_i, last = verdicts[-1]
    ctx["previous_verdict"] = kb_qa_findings.is_qa_verdict(last)
    ctx["previous_findings"] = last.get("findings") if isinstance(last.get("findings"), list) else None
    snaps = _verify_snapshots(history)
    reviewed = [s for i, s in snaps if i < last_i]
    current = [s for i, s in snaps if i > last_i]
    if not reviewed or not current:
        ctx["changed_since_last_round"] = None  # no fingerprints (pre-5.6 history): review everything
        return ctx
    before, after = reviewed[-1], current[-1]
    ctx["changed_since_last_round"] = sorted(p for p in after if before.get(p) != after[p])
    ctx["new_files"] = sorted(p for p in after if p not in before)
    ctx["dropped_files"] = sorted(p for p in before if p not in after)
    return ctx


_FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---", re.S)


def board_settings(board: Path) -> dict[str, Any]:
    """Settings from <board>/QA.md frontmatter (only max_rounds so far); invalid values fall back to defaults."""
    settings: dict[str, Any] = {"max_rounds": DEFAULT_MAX_ROUNDS}
    qa_md = Path(board) / "QA.md"
    try:
        text = qa_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return settings
    m = _FM_RE.match(text)
    if not m:
        return settings
    mr = re.search(r"^max_rounds:\s*(\d+)\s*$", m.group(1), re.M)
    if mr:
        n = int(mr.group(1))
        if MIN_MAX_ROUNDS <= n <= MAX_MAX_ROUNDS:
            settings["max_rounds"] = n
    return settings


def guidance(round_no: int, max_rounds: int) -> Optional[str]:
    parts = []
    if round_no >= 2:
        parts.append(REVIEW_GUIDANCE.format(round=round_no))
    if round_no == max_rounds:
        parts.append(CAP_GUIDANCE.format(max_rounds=max_rounds))
    elif round_no > max_rounds:
        parts.append(PAST_CAP_GUIDANCE.format(round=round_no, max_rounds=max_rounds))
    return " ".join(parts) or None


def has_intent_line(note: str) -> bool:
    """True when the note has 'Intent:' followed by an actual statement on the same line."""
    return bool(re.search(r"(?i)\bintent\s*:[ \t]*\S", note or ""))
