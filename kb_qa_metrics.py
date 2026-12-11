#!/usr/bin/env python3
"""kb_qa_metrics.py - Read-only QA loop metrics for a Kanban board (v5.6 T002a).

A QA *round* is one kb-qa verdict, as recognised by
`kb_qa_findings.is_qa_verdict`: an entry with an explicit verdict (5.6+), or an
older `verify -> done` by kb-qa or `verify -> build` with the "[QA REJECTED]"
note. A worker moving a ticket out of verify is not a round. Human approvals bypass the history log, so they are
read from the ticket's `manual_approval` frontmatter instead.

Nothing here writes to the board. `--write-baseline` writes a JSON snapshot
to a path outside the board (default evals/qa/baseline.json).
"""
from __future__ import annotations

import argparse
import datetime
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Iterable, Optional

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb
import kb_history
import kb_qa_findings
import kb_qa_outcomes

QA_ACTOR = "kb-qa"
SCHEMA_VERSION = 1


def _parse_ts(value: Any) -> Optional[datetime.datetime]:
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        ts = datetime.datetime.fromisoformat(text)
    except ValueError:
        try:
            ts = datetime.datetime.fromisoformat(text[:10])
        except ValueError:
            return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=datetime.timezone.utc)
    return ts


def qa_rounds(history: Iterable[dict]) -> list[dict]:
    """Return the kb-qa verdicts in a ticket's history, oldest first."""
    rounds = []
    for e in history:
        verdict = kb_qa_findings.is_qa_verdict(e, QA_ACTOR)
        if verdict == "approve":
            rounds.append({"ts": e.get("ts"), "verdict": "approve"})
        elif verdict == "reject":
            findings = e.get("findings")
            if isinstance(findings, list):
                cats = sorted({str(f.get("category")) for f in findings
                               if isinstance(f, dict) and f.get("severity") in ("P0", "P1") and not f.get("pre_existing")})
            else:
                cats = []
            rounds.append({"ts": e.get("ts"), "verdict": "reject", "categories": cats or ["unstructured"]})
    return rounds


def ticket_metrics(ref: str, history: list[dict], meta: dict, since: Optional[datetime.datetime] = None) -> Optional[dict]:
    """Summarise one ticket's QA journey, or None if it never reached a verdict in the window."""
    rounds = qa_rounds(history)
    if since is not None:
        rounds = [r for r in rounds if (_parse_ts(r["ts"]) or since) >= since]
    manual = bool(meta.get("manual_approval"))
    if manual and since is not None:
        manual = (_parse_ts(meta.get("since")) or since) >= since
    # v5.6 T009: decisions by kb-qa-arbiter (not kb-qa rounds).
    arbiter = [str(e["arbiter_decision"]) for e in history if e.get("arbiter_decision")
               and (since is None or (_parse_ts(e.get("ts")) or since) >= since)]
    if not rounds and not manual and not arbiter:
        return None

    first_pass = next((i for i, r in enumerate(rounds) if r["verdict"] == "approve"), None)
    if first_pass is not None:
        outcome = "passed_qa"
        rounds_to_pass: Optional[int] = first_pass + 1
    elif arbiter and arbiter[-1] in ("approve", "rescope"):
        outcome = "passed_arbiter"
        rounds_to_pass = None
    elif manual:
        outcome = "manual_approval"
        rounds_to_pass = None
    else:
        outcome = "open"
        rounds_to_pass = None
    return {
        "ref": ref,
        "project": ref.split("/", 1)[0],
        "rounds": len(rounds),
        "rejections": sum(1 for r in rounds if r["verdict"] == "reject"),
        "reject_categories": [c for r in rounds if r["verdict"] == "reject" for c in r["categories"]],
        "rounds_to_pass": rounds_to_pass,
        "outcome": outcome,
        "arbiter_decisions": arbiter,
        # T004: worker answers per finding and kb-qa rulings on disputes, with categories.
        **kb_qa_outcomes.ticket_stats(
            history, (lambda e: True) if since is None else (lambda e: (_parse_ts(e.get("ts")) or since) >= since)),
        "status": meta.get("status"),
    }


def _count(items: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in items:
        out[c] = out.get(c, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))


def _outcome_summary(rows: list[dict]) -> dict:
    """Action rate (fixed share), dispute and wont_fix rates, and the withdrawn rate (false-flag signal)."""
    outs = [o for r in rows for o in r.get("outcomes", [])]
    rul = [x for r in rows for x in r.get("rulings", [])]
    by_cat: dict[str, dict[str, int]] = {}
    for item, key in [(o, o["outcome"]) for o in outs] + [(x, x["ruling"]) for x in rul]:
        cat = by_cat.setdefault(str(item.get("category") or "unknown"), {})
        cat[key] = cat.get(key, 0) + 1

    def share(items: list, key: str, value: str) -> Optional[float]:
        return round(sum(1 for i in items if i[key] == value) / len(items), 3) if items else None
    return {
        "answered": len(outs),
        "action_rate": share(outs, "outcome", "fixed"),
        "dispute_rate": share(outs, "outcome", "disputed"),
        "wont_fix_rate": share(outs, "outcome", "wont_fix"),
        "rulings": len(rul),
        "withdrawn_rate": share(rul, "ruling", "withdrawn"),
        "by_category": dict(sorted(by_cat.items())),
    }


def _summary(rows: list[dict]) -> dict:
    passed = [r for r in rows if r["outcome"] == "passed_qa"]
    manual = [r for r in rows if r["outcome"] == "manual_approval"]
    arbitrated = [r for r in rows if r.get("arbiter_decisions")]
    escalated = [r for r in arbitrated if "escalate_human" in r["arbiter_decisions"]]
    open_rows = [r for r in rows if r["outcome"] == "open"]
    to_pass = sorted(r["rounds_to_pass"] for r in passed)
    histogram: dict[str, int] = {}
    for n in to_pass:
        histogram[str(n)] = histogram.get(str(n), 0) + 1
    finished = len(passed) + len(manual)
    total_rounds = sum(r["rounds"] for r in rows)
    total_rejections = sum(r["rejections"] for r in rows)
    return {
        "tickets_audited": len(rows),
        "passed_by_qa": len(passed),
        "manual_approvals": len(manual),
        "open_after_rejection": len(open_rows),
        "qa_rounds": total_rounds,
        "rejections": total_rejections,
        "reject_rate_per_round": round(total_rejections / total_rounds, 3) if total_rounds else None,
        "first_round_pass_share": round(sum(1 for n in to_pass if n == 1) / len(to_pass), 3) if to_pass else None,
        "rounds_to_pass": {
            "median": statistics.median(to_pass) if to_pass else None,
            "p90": to_pass[min(len(to_pass) - 1, int(0.9 * len(to_pass)))] if to_pass else None,
            "max": to_pass[-1] if to_pass else None,
            "histogram": histogram,
        },
        "human_share": round(len(manual) / finished, 3) if finished else None,
        # Arbiter (T009): share of audited tickets it decided, its decision mix, and how often it handed to a person.
        "arbiter_rate": round(len(arbitrated) / len(rows), 3) if rows else None,
        "arbiter_decisions": _count(d for r in arbitrated for d in r["arbiter_decisions"]),
        "passed_by_arbiter": sum(1 for r in rows if r["outcome"] == "passed_arbiter"),
        "human_escalation_rate": round(len(escalated) / len(rows), 3) if rows else None,
        "finding_outcomes": _outcome_summary(rows),
        # Blocking-finding categories per rejection; rejections without structured findings count as "unstructured".
        "reject_categories": _count(c for r in rows for c in r.get("reject_categories", [])),
    }


def compute(board: Path, project: Optional[str] = None, since: Optional[str] = None, top: int = 5) -> dict:
    """Board-wide QA loop metrics. Read-only."""
    since_ts = _parse_ts(since) if since else None
    if since and since_ts is None:
        raise ValueError(f"Invalid 'since' timestamp: {since!r} (use ISO 8601, e.g. 2026-12-01)")
    rows: list[dict] = []
    for t in kb.api_list(board, project):
        ref = t["ref"]
        try:
            meta, _ = kb.parse_frontmatter(Path(t["path"]).read_text(encoding="utf-8"))
        except OSError:
            continue
        row = ticket_metrics(ref, kb_history.read_history(ref, board), meta, since_ts)
        if row:
            rows.append(row)

    by_project: dict[str, dict] = {}
    for slug in sorted({r["project"] for r in rows}):
        by_project[slug] = _summary([r for r in rows if r["project"] == slug])

    loops = sorted((r for r in rows if r["rounds"] > 1), key=lambda r: (-r["rounds"], r["ref"]))[:top]
    return {
        "schema": SCHEMA_VERSION,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window": {"project": project, "since": since},
        "totals": _summary(rows),
        "by_project": by_project,
        "longest_loops": [{k: r[k] for k in ("ref", "rounds", "outcome", "status")} for r in loops],
        "notes": [
            "A round is one kb-qa verdict from verify (approve -> done, reject -> build/blocked).",
            "Manual approvals come from ticket frontmatter; they are not in the history log.",
        ],
    }


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Read-only QA loop metrics for a Kanban board")
    ap.add_argument("--board", default=None, help="Board directory (default: kb.board_root())")
    ap.add_argument("--project", default=None)
    ap.add_argument("--since", default=None, help="ISO date/time; only verdicts at or after it count")
    ap.add_argument("--write-baseline", nargs="?", const=str(ROOT / "evals" / "qa" / "baseline.json"), default=None,
                    help="Also write the result as JSON to this path (default evals/qa/baseline.json)")
    args = ap.parse_args(argv)

    board = Path(args.board).resolve() if args.board else kb.board_root()
    res = compute(board, project=args.project, since=args.since)
    text = json.dumps(res, indent=2)
    if args.write_baseline:
        out = Path(args.write_baseline)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
