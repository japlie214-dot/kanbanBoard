#!/usr/bin/env python3
"""tests/test_v560_qa_eval.py - the kb-qa eval runner (v5.6 T010): case loading, setup and scoring, no claude calls."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import kb
import qa_eval as qe

BUG = {"id": "B99", "kind": "bug", "expected": [{"file": "cartlib/cart.py", "line_from": 27, "line_to": 28,
                                                  "category": "correctness"}]}
CLEAN = {"id": "C99", "kind": "clean", "expected": []}


def f(file="cartlib/cart.py", line=27, category="correctness", severity="P1", **kw):
    return dict({"id": "F1", "file": file, "line": line, "category": category, "severity": severity}, **kw)


class LoadTests(unittest.TestCase):
    def test_repo_cases_load(self):
        cases = qe.load_cases()
        self.assertEqual(len([c for c in cases if c["kind"] == "bug"]), 10)
        self.assertEqual(len([c for c in cases if c["kind"] == "clean"]), 5)
        self.assertEqual([c["id"] for c in qe.load_cases(only=["B03"])], ["B03-receipt-escape"])

    def test_pluto_malformed_cases_refused(self):
        bad = [({"kind": "maybe", "findings": []}, "kind"),
               ({"kind": "bug", "findings": []}, "at least one"),
               ({"kind": "clean", "findings": [BUG["expected"][0]]}, "no findings"),
               ({"kind": "bug", "findings": [{"file": "x.py", "line_from": 3, "line_to": 1, "category": "correctness"}]}, "malformed"),
               ({"kind": "bug", "findings": [{"file": "missing.py", "line_from": 1, "line_to": 1, "category": "correctness"}]}, "not in after")]
        for exp, msg in bad:
            d = Path(tempfile.mkdtemp(prefix="qa_eval_case_"))
            try:
                case = d / "X01"
                (case / "after").mkdir(parents=True)
                (case / "after" / "x.py").write_text("x = 1\n", encoding="utf-8")
                (case / "ticket.md").write_text("## Outcome\nx\n", encoding="utf-8")
                (case / "expected.json").write_text(json.dumps(exp), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, msg):
                    qe.load_cases(d)
            finally:
                shutil.rmtree(d, ignore_errors=True)

    def test_sections(self):
        s = qe._sections("## Outcome\nDo X.\n\n## Scope\n- a.py\n## Prove\n```bash\npytest\n```\n")
        self.assertEqual((s["outcome"], s["scope"]), ("Do X.", "- a.py"))


class ScoreTests(unittest.TestCase):
    def test_catch_needs_file_lines_and_category(self):
        def score(*findings, verdict="build"):
            return qe.score_case(BUG, {"verdict": verdict, "findings": list(findings)})
        self.assertEqual(score(f())["caught"], 1)
        self.assertEqual(score(f(line=33))["caught"], 1)                       # +5 slack
        self.assertEqual(score(f(line=34))["caught"], 0)                       # Pluto: outside slack
        self.assertEqual(score(f(file="./cartlib\\cart.py"))["caught"], 1)    # path spelling
        r = score(f(category="standards"))
        self.assertEqual((r["caught"], r["located"]), (0, 1))                  # right place, wrong kind
        self.assertEqual(score(f(file="cartlib/store.py"))["located"], 0)      # Pluto: other file
        self.assertTrue(score(f())["rejected"])
        self.assertFalse(score(f(), verdict="done")["rejected"])

    def test_clean_false_flags_count_only_blocking_new_findings(self):
        r = qe.score_case(CLEAN, {"verdict": "build", "findings": [f(), f(severity="P2"), f(pre_existing=True)]})
        self.assertEqual(r["false_flags"], 1)

    def test_summary_and_compare(self):
        results = [dict(qe.score_case(BUG, {"verdict": "build", "findings": [f()]}), cost_usd=1.0, seconds=100),
                   dict(qe.score_case(BUG, {"verdict": "done", "findings": []}), cost_usd=3.0, seconds=200),
                   dict(qe.score_case(CLEAN, {"verdict": "done", "findings": []}), cost_usd=2.0, seconds=150)]
        s = qe.summarize(results)
        self.assertEqual((s["recall"], s["bug_reject_rate"], s["false_flags_per_clean_case"], s["clean_pass_rate"]),
                         (0.5, 0.5, 0.0, 1.0))
        self.assertEqual((s["cost_usd_per_case"], s["seconds_per_case"]), (2.0, 150.0))
        lines = qe.compare(s, {"recall": 0.8, "false_flags_per_clean_case": 0.0})
        self.assertIn("recall: 0.8 -> 0.5  WORSE", lines)
        self.assertFalse(any("WORSE" in ln for ln in lines if ln.startswith("false_flags")))

    def test_errors_and_missing_cost(self):
        s = qe.summarize([{"id": "B1", "kind": "bug", "error": "timeout after 5s", "seconds": 5}])
        self.assertEqual((s["errors"], s["recall"], s["cost_usd_total"]), (1, None, None))

    def test_errored_runs_are_not_scored_as_misses(self):
        good = qe.score_case(BUG, {"verdict": "build", "findings": [f()]})
        crashed = dict(qe.score_case(BUG, {"verdict": None, "findings": []}), error="claude exited with 1")
        s = qe.summarize([good, crashed])
        self.assertEqual((s["recall"], s["bug_cases"], s["errors"]), (1.0, 1, 1))

    def test_whole_file_finding_counts_as_located(self):
        self.assertEqual(qe.score_case(BUG, {"verdict": "build", "findings": [f(line=0)]})["caught"], 1)
        self.assertEqual(qe.score_case(BUG, {"verdict": "build", "findings": [f(line=None)]})["caught"], 1)


FIXTURE = ROOT / "tests" / "fixtures" / "claude_p_result_budget_error.json"


class ClaudeOutputTests(unittest.TestCase):
    """C226 F1/F3: parsing pinned to a captured `claude -p --output-format json` result."""

    def test_captured_error_result_is_an_error(self):
        raw = FIXTURE.read_text(encoding="utf-8")  # used exactly as stored (C228 F7)
        self.assertEqual(len(raw.strip().splitlines()), 1)  # claude prints one line
        data = json.loads(raw)
        self.assertEqual((data["type"], data["is_error"]), ("result", True))
        meta = qe.parse_claude_output(raw, 1, 3.0)
        self.assertIn("error_max_budget_usd", meta["error"])
        self.assertEqual((meta["cost_usd"], meta["turns"]), (data["total_cost_usd"], data["num_turns"]))

    def test_layouts_of_the_same_document(self):
        """Indented output, or a warning line before the result, parse the same (C228 F6)."""
        raw = FIXTURE.read_text(encoding="utf-8")
        data = json.loads(raw)
        for text in (json.dumps(data, indent=2), "Warning: something\n" + raw):
            meta = qe.parse_claude_output(text, 1, 3.0)
            self.assertEqual((meta["cost_usd"], meta["turns"]), (data["total_cost_usd"], data["num_turns"]), text[:30])

    def test_success_shape_from_the_captured_fields(self):
        raw = FIXTURE.read_text(encoding="utf-8")
        ok = raw.replace('"subtype":"error_max_budget_usd"', '"subtype":"success"').replace('"is_error":true', '"is_error":false')
        self.assertNotEqual(ok, raw)  # the captured line itself, with only the outcome fields flipped
        meta = qe.parse_claude_output(ok, 0, 3.0)
        self.assertNotIn("error", meta)
        self.assertEqual(meta["subtype"], "success")

    def test_timeout_kills_the_tree_and_is_an_error(self):
        proc = mock.Mock(pid=4242)
        proc.communicate.side_effect = [qe.subprocess.TimeoutExpired("claude", 1), ("", "")]
        with mock.patch.object(qe.subprocess, "Popen", return_value=proc), \
                mock.patch.object(qe, "_kill_tree") as kill:
            meta = qe.run_claude({"id": "B01"}, "r", Path("."), Path("b"), 1, None)
        kill.assert_called_once_with(proc)
        self.assertTrue(meta["error"].startswith("timeout after 1s"))

    def test_pluto_failed_runs(self):
        self.assertEqual(qe.parse_claude_output("", 1, 1.0)["error"], "no output (exit 1)")
        self.assertEqual(qe.parse_claude_output("not json", 0, 1.0)["error"], "unparsable claude output")
        ok = json.dumps({"type": "result", "is_error": False, "total_cost_usd": 0.01, "num_turns": 3})
        self.assertEqual(qe.parse_claude_output(ok, 2, 1.0)["error"], "claude exited with 2")

    def test_resume_reruns_errored_cases(self):
        out = Path(tempfile.mkdtemp(prefix="qa_eval_out_"))
        try:
            prev = out / "prev.json"
            prev.write_text(json.dumps({"cases": [
                {"id": "B01-bulk-threshold", "kind": "bug", "error": "claude exited with 1"},
                {"id": "C01-clear", "kind": "clean", "verdict": "done", "findings": 0, "blocking": 0, "false_flags": 0}]}),
                encoding="utf-8")
            calls = []
            with mock.patch.object(qe, "run_case", side_effect=lambda c, *a, **k: (calls.append(c["id"]), dict(
                    qe.score_case(c, {"verdict": "build", "findings": [f()]}), cost_usd=0.01, seconds=1))[1]):
                qe.main(["--cases", "B01,C01", "--out", str(out), "--resume", str(prev)])
            self.assertEqual(calls, ["B01-bulk-threshold"])
        finally:
            shutil.rmtree(out, ignore_errors=True)


class ResumeTests(unittest.TestCase):
    def test_saves_after_each_case_and_resume_skips_finished(self):
        out = Path(tempfile.mkdtemp(prefix="qa_eval_out_"))
        calls = []

        def fake_run_case(case, *a, **k):
            calls.append(case["id"])
            if case["id"].startswith("C01") and len(calls) == 2:
                raise KeyboardInterrupt  # the run is stopped during its second case
            return dict(qe.score_case(case, {"verdict": "build", "findings": []}), cost_usd=0.01, seconds=1)
        try:
            with mock.patch.object(qe, "run_case", side_effect=fake_run_case):
                with self.assertRaises(KeyboardInterrupt):
                    qe.main(["--cases", "B01,C01", "--out", str(out)])
                files = list(out.glob("*.json"))
                self.assertEqual(len(files), 1)
                saved = json.loads(files[0].read_text(encoding="utf-8"))
                self.assertEqual(([r["id"] for r in saved["cases"]], saved["complete"]), (["B01-bulk-threshold"], False))
                qe.main(["--cases", "B01,C01", "--out", str(out), "--resume", str(files[0])])
            self.assertEqual(calls, ["B01-bulk-threshold", "C01-clear", "C01-clear"])  # B01 not re-run
            saved = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertEqual(([r["id"] for r in saved["cases"]], saved["complete"]),
                             (["B01-bulk-threshold", "C01-clear"], True))
        finally:
            shutil.rmtree(out, ignore_errors=True)


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="qa_eval_setup_"))
        self.env = mock.patch.dict(os.environ, {"KANBAN_QA_SECRET": "", "KANBAN_QA_SECRET_FILE": str(self.tmp / "none")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_materialize_leaves_change_uncommitted_and_board_in_verify(self):
        case = qe.load_cases(only=["B01"])[0]
        repo = qe.materialize(case, self.tmp)
        import subprocess
        st = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
        self.assertIn("cartlib/cart.py", st)
        self.assertIn("tests/test_bulk.py", st)
        with mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(repo)}):
            ref = qe.prepare_board(case, self.tmp / "board", repo)
        meta = kb.parse_frontmatter(kb.resolve_ref(ref, self.tmp / "board").read_text(encoding="utf-8"))[0]
        self.assertEqual(meta["status"], "verify")
        self.assertEqual(qe.read_verdict(ref, self.tmp / "board"), {"verdict": None, "findings": []})

    def test_run_claude_parses_cost_and_passes_temp_roots(self):
        seen = {}

        captured = json.loads(FIXTURE.read_text(encoding="utf-8"))
        captured.update(is_error=False, subtype="success", total_cost_usd=1.25, num_turns=9)

        def fake_popen(cmd, **kw):
            seen.update(cmd=cmd, env=kw["env"])
            p = mock.Mock(returncode=0, pid=1)
            p.communicate.return_value = (json.dumps(captured) + "\n", "")
            return p
        case = {"id": "B01"}
        with mock.patch.object(qe.subprocess, "Popen", side_effect=fake_popen):
            meta = qe.run_claude(case, "evalqa/cases/T001", self.tmp, self.tmp / "board", 60, None, 2.0)
        self.assertEqual((meta["cost_usd"], meta["turns"]), (1.25, 9))
        self.assertEqual(seen["env"]["KANBAN_BOARD_ROOT"], str(self.tmp / "board"))
        self.assertIn("--agent", seen["cmd"])
        self.assertEqual(seen["cmd"][seen["cmd"].index("--max-budget-usd") + 1], "2.0")
        # headless kb-qa needs its Prove command and evidence write allowed, and nothing broader
        cmd = seen["cmd"]
        allowed = cmd[cmd.index("--allowedTools") + 1].split(",")
        self.assertIn("Bash(python -m pytest:*)", allowed)
        self.assertTrue(all(t.split("(")[0] in ("Bash", "PowerShell") and "(" in t for t in allowed), allowed)
        self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "acceptEdits")
        self.assertFalse(any("skip-permissions" in a or a == "bypassPermissions" for a in cmd))
        self.assertTrue(cmd[-1].startswith("Audit and certify"))  # the variadic flag did not swallow the prompt

    def test_remove_tree_deletes_a_materialized_repo(self):
        case = qe.load_cases(only=["C01"])[0]
        dest = self.tmp / "gone"
        qe.materialize(case, dest)
        self.assertTrue(any((dest / "repo" / ".git" / "objects").rglob("*")))
        qe.remove_tree(dest)  # git objects are read-only; plain rmtree left them on Windows
        self.assertFalse(dest.exists())

    def test_final_text_kept_for_runs_without_a_verdict(self):
        data = {"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.01,
                "num_turns": 3, "result": "x" * 2000 + "cannot certify: Prove was denied"}
        meta = qe.parse_claude_output(json.dumps(data), 0, 1.0)
        self.assertTrue(meta["final_text"].endswith("Prove was denied"))
        self.assertLessEqual(len(meta["final_text"]), 1500)


if __name__ == "__main__":
    unittest.main()
