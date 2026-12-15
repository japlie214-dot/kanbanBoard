#!/usr/bin/env python3
"""qa_eval.py - score kb-qa on seeded cases (v5.6 T010).

Each case in evals/qa/cases/<id>/ is the fixture repo evals/qa/base plus a change:
  after/         files as they are after the change (copied over the base, left uncommitted like real work)
  ticket.md      ## Outcome / ## Scope / ## Prove for the ticket kb-qa audits
  expected.json  {"kind": "bug"|"clean", "findings": [{file, line_from, line_to, category}]}

For each case the runner builds a temp git repo and a temp board, puts the ticket in verify, runs
`claude -p --agent kb-qa` with KANBAN_BOARD_ROOT / KANBAN_WORKSPACE_ROOT pointing at them, and reads kb-qa's
structured findings from the temp ticket's history. Nothing touches the real board.

Scores: a catch is a finding on the same file whose line range overlaps the expected range within +-5 lines and
has the same category ("located" ignores the category). Clean cases measure false flags: any blocking finding
(P0/P1, not pre-existing) on a correct change.

  python scripts/qa_eval.py --check                 # materialize every case and run its tests, no claude
  python scripts/qa_eval.py --cases B01,C01         # run kb-qa on two cases
  python scripts/qa_eval.py --compare evals/qa/results/<file>.json
Results go to evals/qa/results/<UTC timestamp>.json.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EVAL_DIR = ROOT / "evals" / "qa"
LINE_SLACK = 5
PROJECT, EPIC = "evalqa", "cases"
BLOCKING = ("P0", "P1")


# ---------------------------------------------------------------- cases
def load_cases(cases_dir: Path = EVAL_DIR / "cases", only: Optional[list[str]] = None) -> list[dict]:
    out = []
    for d in sorted(p for p in Path(cases_dir).iterdir() if p.is_dir()):
        if only and not any(d.name == o or d.name.startswith(o + "-") or d.name.startswith(o) for o in only):
            continue
        exp = json.loads((d / "expected.json").read_text(encoding="utf-8"))
        if exp.get("kind") not in ("bug", "clean"):
            raise ValueError(f"{d.name}: expected.json kind must be 'bug' or 'clean'")
        if exp["kind"] == "bug" and not exp.get("findings"):
            raise ValueError(f"{d.name}: a bug case needs at least one expected finding")
        if exp["kind"] == "clean" and exp.get("findings"):
            raise ValueError(f"{d.name}: a clean case expects no findings")
        for f in exp.get("findings", []):
            if not {"file", "line_from", "line_to", "category"} <= set(f) or f["line_from"] > f["line_to"]:
                raise ValueError(f"{d.name}: malformed expected finding {f}")
            if not (d / "after" / f["file"]).is_file():
                raise ValueError(f"{d.name}: expected file {f['file']} is not in after/")
        after = sorted(str(p.relative_to(d / "after")).replace("\\", "/") for p in (d / "after").rglob("*") if p.is_file())
        out.append({"id": d.name, "dir": d, "kind": exp["kind"], "expected": exp.get("findings", []),
                    "ticket": (d / "ticket.md").read_text(encoding="utf-8"), "files": after})
    return out


def _sections(ticket_md: str) -> dict[str, str]:
    parts, cur = {}, None
    for line in ticket_md.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip().lower()
            parts[cur] = []
        elif cur:
            parts[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in parts.items()}


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "eval", "GIT_AUTHOR_EMAIL": "eval@example.invalid",
                        "GIT_COMMITTER_NAME": "eval", "GIT_COMMITTER_EMAIL": "eval@example.invalid"})


def materialize(case: dict, dest: Path, base: Path = EVAL_DIR / "base") -> Path:
    """Base committed, the case's change left in the working tree."""
    repo = dest / "repo"
    shutil.copytree(base, repo, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    for rel in case["files"]:
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(case["dir"] / "after" / rel, target)
    return repo


def run_tests(repo: Path) -> tuple[bool, str]:
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=repo,
                       capture_output=True, text=True, timeout=300)
    tail = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode == 0, tail


def check_case(case: dict) -> dict:
    """The change's own tests pass (bugs must not be caught by a red test) and expected lines exist."""
    with tempfile.TemporaryDirectory(prefix="qa_eval_chk_") as tmp:
        repo = materialize(case, Path(tmp))
        ok, tail = run_tests(repo)
        problems = [] if ok else [f"tests fail: {tail}"]
        for f in case["expected"]:
            n = len((repo / f["file"]).read_text(encoding="utf-8").splitlines())
            if f["line_to"] > n:
                problems.append(f"{f['file']} has {n} lines, expected range ends at {f['line_to']}")
    return {"id": case["id"], "ok": not problems, "problems": problems, "tests": tail}


# ---------------------------------------------------------------- board setup
def prepare_board(case: dict, board: Path, repo: Path) -> str:
    """A ticket in verify on a temp board, with checkpoints the gates accept."""
    import kb
    s = _sections(case["ticket"])
    kb.api_init(PROJECT, EPIC, board)
    ref = kb.api_create(f"{PROJECT}/{EPIC}/T001", f"eval {case['id']}", board)["ref"]
    kb.api_ticket_edit(ref, board=board, outcome=s.get("outcome", ""), scope=s.get("scope", ""),
                       plan="- [ ] A1 [START] Implement the change\n"
                            "- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Tests for the outcome pass\n",
                       prove=s.get("prove", "```bash\npython -m pytest -q\n```"))
    kb.api_move(ref, "build", "eval", board, agent_id="eval-worker")
    kb.api_checkpoint(ref, checked_nodes=["A1", "A2"],
                      node_proofs={"A1": "change applied in the working tree",
                                   "A2": "python -m pytest -q passes"},
                      files=case["files"], board=board)
    kb.api_move(ref, "verify", "ready for kb-qa", board, workspace=str(repo))
    return ref


def read_verdict(ref: str, board: Path) -> dict:
    import kb_history
    import kb_qa_findings
    hist = kb_history.read_history(ref, board)
    verdicts = [e for e in hist if kb_qa_findings.is_qa_verdict(e)]
    if not verdicts:
        return {"verdict": None, "findings": []}
    last = verdicts[-1]
    return {"verdict": last.get("to") or last.get("status"),
            "findings": [f for f in (last.get("findings") or []) if isinstance(f, dict)]}


PROMPT = """Audit and certify ticket {ref} (workspace {repo}). It is in verify.
This is an evaluation run on a temporary board and a temporary repo; follow your normal procedure.
Review the uncommitted change (git diff), run the ## Prove command, and look for bugs, security holes, gaps between
the change and its ## Outcome, and tests that do not really test it. Report every problem as a structured finding
(id, severity, category, file, line, summary, failure_scenario). Approve or reject via kanban_qa.
Never read or print real passkeys or secrets. Keep kanban tool text ASCII. Write evidence at
{repo}/evidence-{case}.md."""


EVAL_ALLOWED_TOOLS = (
    "Bash(python -m pytest:*)", "Bash(git diff:*)", "Bash(git status:*)", "Bash(git log:*)", "Bash(git show:*)",
    "PowerShell(python -m pytest:*)", "PowerShell(git diff:*)", "PowerShell(git status:*)",
    "PowerShell(git log:*)", "PowerShell(git show:*)",
)


def run_claude(case: dict, ref: str, repo: Path, board: Path, timeout: int, model: Optional[str],
               budget_usd: float = 5.0, extra: str = "") -> dict:
    env = {**os.environ, "KANBAN_BOARD_ROOT": str(board), "KANBAN_WORKSPACE_ROOT": str(repo)}
    # Headless runs cannot answer permission prompts: without these kb-qa is denied the Prove command and its
    # evidence file, and (rightly) will not certify. Only the temp repo's tests, read-only git and writes in the
    # temp repo (the working directory, via acceptEdits) are allowed.
    cmd = ["claude", "-p", "--agent", "kb-qa",
           "--allowedTools", ",".join(EVAL_ALLOWED_TOOLS), "--permission-mode", "acceptEdits",
           "--output-format", "json", "--max-budget-usd", str(budget_usd),
           PROMPT.format(ref=ref, repo=repo.as_posix(), case=case["id"]) + extra]
    if model:
        cmd[1:1] = ["--model", model]
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            encoding="utf-8", errors="replace", start_new_session=(os.name != "nt"))
    try:
        out, _err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)  # the MCP server and hooks are grandchildren; take them down too (C226 F5)
        return {"error": f"timeout after {timeout}s", "seconds": round(time.time() - t0, 1)}
    return parse_claude_output(out, proc.returncode, round(time.time() - t0, 1))


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=30)
        else:
            import signal
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        proc.kill()
    try:
        proc.communicate(timeout=10)
    except (subprocess.TimeoutExpired, ValueError):
        pass


def parse_claude_output(out: str, exit_code: int, seconds: float) -> dict:
    """Cost and turns from `claude -p --output-format json`; any failed run is marked as an error (C226 F1),
    so it is left out of the scores and re-run by --resume."""
    meta: dict = {"seconds": seconds, "exit": exit_code}
    data: dict = {}
    text = (out or "").strip()
    try:
        data = json.loads(text) if text else {}  # one JSON document, on one line or indented (C228 F6)
    except json.JSONDecodeError:
        try:
            data = json.loads(text.splitlines()[-1])  # warnings printed before the result line
        except (json.JSONDecodeError, IndexError):
            meta["error"] = "unparsable claude output"
    if isinstance(data, dict) and data:
        meta.update({"cost_usd": data.get("total_cost_usd"), "turns": data.get("num_turns"),
                     "is_error": data.get("is_error"), "subtype": data.get("subtype")})
        if isinstance(data.get("result"), str):
            meta["final_text"] = data["result"][-1500:]  # kb-qa's last words: why a run left no verdict
    if "error" not in meta:
        if not data:
            meta["error"] = f"no output (exit {exit_code})"
        elif data.get("is_error"):
            meta["error"] = f"claude reported an error: {data.get('subtype') or 'unknown'}"
        elif exit_code != 0:
            meta["error"] = f"claude exited with {exit_code}"
    return meta


# ---------------------------------------------------------------- scoring
def _norm(path: str) -> str:
    return str(path or "").replace("\\", "/").lstrip("./").lower()


def _overlaps(f: dict, e: dict, slack: int = LINE_SLACK) -> bool:
    try:
        line_from = int(f.get("line") or f.get("line_from") or 0)
        line_to = int(f.get("line_to") or line_from)
    except (TypeError, ValueError):
        line_from = line_to = 0
    if line_from <= 0:
        return True  # a whole-file finding covers every line of that file (C226 F4)
    return line_from <= e["line_to"] + slack and line_to >= e["line_from"] - slack


def score_case(case: dict, verdict: dict) -> dict:
    findings = verdict.get("findings") or []
    blocking = [f for f in findings if f.get("severity") in BLOCKING and not f.get("pre_existing")]
    res = {"id": case["id"], "kind": case["kind"], "verdict": verdict.get("verdict"),
           "findings": len(findings), "blocking": len(blocking)}
    if case["kind"] == "clean":
        res["false_flags"] = len(blocking)
        return res
    caught, located = [], []
    for e in case["expected"]:
        same_place = [f for f in findings if _norm(f.get("file")).endswith(_norm(e["file"])) and _overlaps(f, e)]
        located.append(bool(same_place))
        caught.append(any(f.get("category") == e["category"] for f in same_place))
    res.update({"expected": len(case["expected"]), "caught": sum(caught), "located": sum(located),
                "rejected": verdict.get("verdict") == "build"})
    return res


def summarize(results: list[dict]) -> dict:
    # A run that failed says nothing about kb-qa's judgement: count it as an error, not a miss (C226 F2).
    scored = [r for r in results if not r.get("error")]
    bugs = [r for r in scored if r["kind"] == "bug" and "caught" in r]
    clean = [r for r in scored if r["kind"] == "clean" and "false_flags" in r]
    exp = sum(r["expected"] for r in bugs)
    costs = [r["cost_usd"] for r in results if isinstance(r.get("cost_usd"), (int, float))]
    secs = [r["seconds"] for r in results if isinstance(r.get("seconds"), (int, float))]
    return {
        "bug_cases": len(bugs), "clean_cases": len(clean),
        "recall": round(sum(r["caught"] for r in bugs) / exp, 3) if exp else None,
        "located_recall": round(sum(r["located"] for r in bugs) / exp, 3) if exp else None,
        "bug_reject_rate": round(sum(r["rejected"] for r in bugs) / len(bugs), 3) if bugs else None,
        "false_flags_per_clean_case": round(sum(r["false_flags"] for r in clean) / len(clean), 3) if clean else None,
        "clean_pass_rate": round(sum(1 for r in clean if r["verdict"] == "done") / len(clean), 3) if clean else None,
        "cost_usd_total": round(sum(costs), 4) if costs else None,
        "cost_usd_per_case": round(sum(costs) / len(costs), 4) if costs else None,
        "seconds_per_case": round(sum(secs) / len(secs), 1) if secs else None,
        "errors": sum(1 for r in results if r.get("error")),
    }


def compare(cur: dict, prev: dict) -> list[str]:
    """Lines describing the change from a previous run; worse recall or more false flags are marked."""
    out = []
    for key, better in (("recall", "up"), ("located_recall", "up"), ("false_flags_per_clean_case", "down"),
                        ("clean_pass_rate", "up"), ("cost_usd_per_case", "down"), ("seconds_per_case", "down")):
        a, b = prev.get(key), cur.get(key)
        if a is None or b is None:
            continue
        worse = (b < a) if better == "up" else (b > a)
        out.append(f"{key}: {a} -> {b}{'  WORSE' if worse and a != b else ''}")
    return out


# ---------------------------------------------------------------- main
def remove_tree(path: Path) -> None:
    """rmtree that also removes git's read-only object files, which Windows refuses to delete as they are."""
    def clear_and_retry(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    # claude's child processes (MCP server, hooks) can still be exiting with the repo as their working directory,
    # which leaves the empty folders behind on Windows: retry for a few seconds.
    for attempt in range(6):
        shutil.rmtree(path, onerror=clear_and_retry)
        if not path.exists():
            return
        time.sleep(0.5 * (attempt + 1))


def untracked(repo: Path) -> set[str]:
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=repo,
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return {line[3:].replace("\\", "/") for line in out.splitlines() if line.startswith("?? ")}


def run_case(case: dict, timeout: int, model: Optional[str], keep: bool, budget_usd: float = 5.0,
             extra: str = "") -> dict:
    tmp = Path(tempfile.mkdtemp(prefix=f"qa_eval_{case['id']}_"))
    try:
        repo = materialize(case, tmp)
        board = tmp / "board"
        ref = prepare_board(case, board, repo)
        before = untracked(repo)
        meta = run_claude(case, ref, repo, board, timeout, model, budget_usd, extra)
        # Files kb-qa created in the repo: scratch and test files, not the change itself or its evidence.
        added = sorted(untracked(repo) - before)
        res = score_case(case, read_verdict(ref, board))
        res.update(meta)
        res["new_files"] = [f for f in added if not f.startswith("evidence")]
        res["new_test_files"] = [f for f in res["new_files"] if "test" in f.lower()]
        return res
    finally:
        if not keep:
            remove_tree(tmp)


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", help="comma-separated case ids or prefixes (default: all)")
    ap.add_argument("--check", action="store_true", help="only materialize cases and run their tests")
    ap.add_argument("--timeout", type=int, default=1200, help="seconds per kb-qa run")
    ap.add_argument("--model", help="override kb-qa's model")
    ap.add_argument("--max-budget-usd", type=float, default=5.0, help="spending cap per kb-qa run")
    ap.add_argument("--keep", action="store_true", help="keep temp repos and boards")
    ap.add_argument("--out", type=Path, default=EVAL_DIR / "results")
    ap.add_argument("--compare", type=Path, help="previous results file to compare with")
    ap.add_argument("--resume", type=Path, help="results file of a stopped run: skip its finished cases, append the rest")
    ap.add_argument("--prompt-extra", type=Path,
                    help="text appended to kb-qa's prompt for this run (an experiment arm; recorded in the results)")
    args = ap.parse_args(argv)

    cases = load_cases(only=args.cases.split(",") if args.cases else None)
    if not cases:
        print("no cases matched")
        return 2
    if args.check:
        bad = 0
        for c in cases:
            r = check_case(c)
            bad += not r["ok"]
            print(f"{'ok ' if r['ok'] else 'BAD'} {r['id']}: {r['tests']} {'; '.join(r['problems'])}")
        return 1 if bad else 0

    args.out.mkdir(parents=True, exist_ok=True)
    extra_text = args.prompt_extra.read_text(encoding="utf-8") if args.prompt_extra else ""
    if args.resume:
        path = args.resume
        results = json.loads(path.read_text(encoding="utf-8")).get("cases", [])
    else:
        path = args.out / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
        results = []
    done = {r["id"] for r in results if not r.get("error")}
    results = [r for r in results if r["id"] in done]

    def save(complete: bool) -> dict:
        summary = summarize(results)
        counted = [r for r in results if isinstance(r.get("new_files"), list)]
        if counted:  # files kb-qa left in the repo, per case (only runs that recorded them)
            summary["new_files_per_case"] = round(sum(len(r["new_files"]) for r in counted) / len(counted), 2)
            summary["new_test_files_per_case"] = round(sum(len(r["new_test_files"]) for r in counted) / len(counted), 2)
        report = {"schema": 1, "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "model": args.model or "agent default", "line_slack": LINE_SLACK, "complete": complete,
                  "prompt_extra": extra_text or None,
                  "summary": summary, "cases": results}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)  # saved after every case, so a stopped run keeps what it finished
        return summary

    for c in cases:
        if c["id"] in done:
            print(f"skip {c['id']} (already in {path.name})", flush=True)
            continue
        print(f"running {c['id']} ...", flush=True)
        r = run_case(c, args.timeout, args.model, args.keep, args.max_budget_usd, extra_text)
        print(f"  {json.dumps(r)}", flush=True)
        results.append(r)
        save(complete=False)
    summary = save(complete=True)
    print(json.dumps(summary, indent=2))
    try:
        shown = path.resolve().relative_to(ROOT)
    except ValueError:
        shown = path
    print(f"wrote {shown}")
    if args.compare:
        prev = json.loads(args.compare.read_text(encoding="utf-8")).get("summary", {})
        for line in compare(summary, prev):
            print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
