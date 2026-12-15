"""qa_gate.py - fail when a kb-qa eval run is worse than the recorded baseline (v5.6 T007).

Compares a results file written by scripts/qa_eval.py with evals/qa/baseline.json. A run is refused (exit 2) when
it is incomplete, has errored cases, or covers a different set of cases than the baseline: its numbers would not be
comparable. Otherwise each metric is checked against a margin, because one eval run is noisy (one missed catch out
of ten is 0.1 recall):

  recall, located_recall     may drop by at most 0.10
  clean_pass_rate            may drop by at most 0.20
  false_flags_per_clean_case may rise by at most 0.20
  cost_usd_per_case          may rise to at most 1.5x the baseline

  python scripts/qa_gate.py --results evals/qa/results/<file>.json
  python scripts/qa_gate.py --results <file> --baseline <other baseline>
Exit codes: 0 pass, 1 regression, 2 run or baseline not usable.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "evals" / "qa" / "baseline.json"

# metric -> (direction, kind, margin). "drop": lower is worse; "rise": higher is worse.
# kind "abs" compares the difference; "ratio" compares cur / base.
RULES = {
    "recall": ("drop", "abs", 0.10),
    "located_recall": ("drop", "abs", 0.10),
    "clean_pass_rate": ("drop", "abs", 0.20),
    "false_flags_per_clean_case": ("rise", "abs", 0.20),
    "cost_usd_per_case": ("rise", "ratio", 1.5),
}


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("summary"), dict) or not isinstance(data.get("cases"), list):
        raise ValueError(f"{path}: not a qa_eval results file (needs 'summary' and 'cases')")
    return data


def usable(data: dict, label: str) -> list[str]:
    """Reasons a run cannot be compared; empty when it can."""
    problems = []
    if data.get("complete") is not True:
        problems.append(f"{label} run is not complete")
    errored = [c.get("id") for c in data["cases"] if isinstance(c, dict) and c.get("error")]
    if errored or data["summary"].get("errors"):
        problems.append(f"{label} run has errored cases: {', '.join(map(str, errored)) or data['summary'].get('errors')}")
    return problems


def case_ids(data: dict) -> set[str]:
    return {c["id"] for c in data["cases"] if isinstance(c, dict) and "id" in c}


def check(cur: dict, base: dict) -> tuple[list[str], list[str]]:
    """(regressions, report lines) for two summaries."""
    regressions, lines = [], []
    for key, (direction, kind, margin) in RULES.items():
        a, b = base.get(key), cur.get(key)
        if a is None and b is None:
            continue
        if a is None or b is None:
            regressions.append(f"{key}: baseline {a}, run {b} (one side has no value)")
            continue
        if kind == "ratio":
            bad = a > 0 and b > a * margin
            limit = f"<= {round(a * margin, 4)}"
        elif direction == "drop":
            bad = b < a - margin - 1e-9
            limit = f">= {round(a - margin, 3)}"
        else:
            bad = b > a + margin + 1e-9
            limit = f"<= {round(a + margin, 3)}"
        lines.append(f"{key}: {a} -> {b} (limit {limit}){'  REGRESSION' if bad else ''}")
        if bad:
            regressions.append(f"{key}: {a} -> {b}, limit {limit}")
    return regressions, lines


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path, required=True, help="results file from scripts/qa_eval.py")
    ap.add_argument("--baseline", type=Path, default=BASELINE)
    args = ap.parse_args(argv)

    if not args.baseline.exists():
        print(f"no baseline at {args.baseline}: record one from a complete qa_eval run first", file=sys.stderr)
        return 2
    try:
        base, cur = load(args.baseline), load(args.results)
    except (OSError, ValueError) as e:
        print(f"cannot read: {e}", file=sys.stderr)
        return 2
    problems = usable(base, "baseline") + usable(cur, "results")
    if case_ids(base) != case_ids(cur):
        missing, extra = sorted(case_ids(base) - case_ids(cur)), sorted(case_ids(cur) - case_ids(base))
        problems.append(f"case sets differ (missing {missing}, extra {extra})")
    if problems:
        for p in problems:
            print(f"not comparable: {p}", file=sys.stderr)
        return 2

    regressions, lines = check(cur["summary"], base["summary"])
    for line in lines:
        print(line)
    if regressions:
        print(f"GATE FAIL: {len(regressions)} regression(s)")
        return 1
    print("GATE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
