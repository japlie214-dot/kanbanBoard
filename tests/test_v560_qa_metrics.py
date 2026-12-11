#!/usr/bin/env python3
"""tests/test_v560_qa_metrics.py - QA loop metrics (v5.6 T002a): positive + Pluto negative cases."""
from __future__ import annotations

import datetime
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb
import kb_history
import kb_qa_metrics


def _ts(day: int, hour: int = 0) -> datetime.datetime:
    return datetime.datetime(2026, 12, day, hour, tzinfo=datetime.timezone.utc)


class QaMetricsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        kb.api_init("alpha", "core", self.board)
        kb.api_init("beta", "core", self.board)

    def tearDown(self):
        self.tmp.cleanup()

    def _ticket(self, ref: str, status: str, **meta) -> None:
        project, epic, tid = ref.split("/")
        d = self.board / project / epic
        d.mkdir(parents=True, exist_ok=True)
        fm = {"title": f"ticket {tid}", "status": status, **meta}
        (d / f"{tid}.md").write_text(kb.render_frontmatter(fm, "## Outcome\nx\n"), encoding="utf-8")

    def _move(self, ref: str, frm: str, to: str, actor: str, day: int, hour: int = 0, **kw) -> None:
        if actor == "kb-qa" and frm == "verify" and to == "build":
            kw.setdefault("note", "[QA REJECTED] seeded")
        kb_history.record_transition(ref, frm, to, actor=actor, board=self.board, now=_ts(day, hour), **kw)

    def _seed(self) -> None:
        # T001: passes first round.
        self._ticket("alpha/core/T001", "done")
        self._move("alpha/core/T001", "build", "verify", "worker", 1)
        self._move("alpha/core/T001", "verify", "done", "kb-qa", 1, 1)
        # T002: rejected twice (once to blocked), passes on round 3.
        self._ticket("alpha/core/T002", "done")
        self._move("alpha/core/T002", "build", "verify", "worker", 2)
        self._move("alpha/core/T002", "verify", "build", "kb-qa", 2, 1)
        self._move("alpha/core/T002", "build", "verify", "worker", 2, 2)
        self._move("alpha/core/T002", "verify", "blocked", "kb-qa", 2, 3, extra={"verdict": "reject", "qa_round": 2})
        self._move("alpha/core/T002", "blocked", "verify", "worker", 2, 4)
        self._move("alpha/core/T002", "verify", "done", "kb-qa", 2, 5)
        # T003: rejected once, then a human approved it (no history entry for that).
        self._ticket("beta/core/T003", "done", manual_approval=True, since="2026-12-03T05:00:00Z")
        self._move("beta/core/T003", "build", "verify", "worker", 3)
        self._move("beta/core/T003", "verify", "build", "kb-qa", 3, 1)
        # T004: rejected, still open.
        self._ticket("beta/core/T004", "build")
        self._move("beta/core/T004", "build", "verify", "worker", 4)
        self._move("beta/core/T004", "verify", "build", "kb-qa", 4, 1)
        # T005: never reviewed; a worker pulling a ticket back from verify is not a QA round.
        self._ticket("beta/core/T005", "build")
        self._move("beta/core/T005", "build", "verify", "worker", 5)
        self._move("beta/core/T005", "verify", "build", "worker", 5, 1)
        # Legacy mislabel: a worker's verify -> blocked logged as kb-qa with no verdict is not a round either.
        self._move("beta/core/T005", "build", "verify", "worker", 5, 2)
        self._move("beta/core/T005", "verify", "blocked", "kb-qa", 5, 3, note="waiting on API key")

    def test_board_totals(self):
        self._seed()
        t = kb_qa_metrics.compute(self.board)["totals"]
        self.assertEqual(t["tickets_audited"], 4)
        self.assertEqual(t["passed_by_qa"], 2)
        self.assertEqual(t["manual_approvals"], 1)
        self.assertEqual(t["open_after_rejection"], 1)
        self.assertEqual(t["qa_rounds"], 6)
        self.assertEqual(t["rejections"], 4)
        self.assertEqual(t["first_round_pass_share"], 0.5)
        self.assertEqual(t["rounds_to_pass"]["histogram"], {"1": 1, "3": 1})
        self.assertEqual(t["rounds_to_pass"]["max"], 3)
        self.assertEqual(t["rounds_to_pass"]["median"], 2)
        self.assertEqual(t["human_share"], round(1 / 3, 3))
        self.assertEqual(t["reject_categories"], {"unstructured": 4})

    def test_by_project_and_longest_loops(self):
        self._seed()
        res = kb_qa_metrics.compute(self.board)
        self.assertEqual(res["by_project"]["alpha"]["passed_by_qa"], 2)
        self.assertEqual(res["by_project"]["beta"]["manual_approvals"], 1)
        self.assertEqual(res["longest_loops"][0], {"ref": "alpha/core/T002", "rounds": 3, "outcome": "passed_qa", "status": "done"})
        only_beta = kb_qa_metrics.compute(self.board, project="beta")
        self.assertEqual(list(only_beta["by_project"]), ["beta"])

    def test_since_window(self):
        self._seed()
        t = kb_qa_metrics.compute(self.board, since="2026-12-03")["totals"]
        # T001 and T002 verdicts fall before the window; T003 (reject + manual) and T004 remain.
        self.assertEqual(t["tickets_audited"], 2)
        self.assertEqual(t["passed_by_qa"], 0)
        self.assertEqual(t["manual_approvals"], 1)

    def test_pluto_empty_board_and_bad_since(self):
        t = kb_qa_metrics.compute(self.board)["totals"]
        self.assertEqual(t["tickets_audited"], 0)
        self.assertIsNone(t["first_round_pass_share"])
        self.assertIsNone(t["human_share"])
        with self.assertRaises(ValueError):
            kb_qa_metrics.compute(self.board, since="not-a-date")

    def test_read_only(self):
        self._seed()
        before = sorted((p.relative_to(self.board).as_posix(), p.stat().st_mtime_ns) for p in self.board.rglob("*") if p.is_file())
        kb_qa_metrics.compute(self.board)
        after = sorted((p.relative_to(self.board).as_posix(), p.stat().st_mtime_ns) for p in self.board.rglob("*") if p.is_file())
        self.assertEqual(before, after)

    def test_cli_writes_baseline(self):
        self._seed()
        out = Path(self.tmp.name) / "evals" / "baseline.json"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "kb_qa_metrics.py"), "--board", str(self.board), "--write-baseline", str(out)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        saved = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(saved["totals"]["tickets_audited"], 4)
        self.assertEqual(json.loads(proc.stdout)["totals"], saved["totals"])

    def test_mcp_view_and_viewer_route(self):
        self._seed()
        import mcp_server
        import viewer
        sent = []
        orig = mcp_server.send_tool_result
        mcp_server.send_tool_result = lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))
        try:
            mcp_server.handle_tool_call(1, "kanban_board", {"view": "qa_metrics", "project": "alpha"}, self.board, mode="work")
            mcp_server.handle_tool_call(2, "kanban_board", {"view": "qa_metrics", "since": "nope"}, self.board, mode="work")
        finally:
            mcp_server.send_tool_result = orig
        self.assertFalse(sent[0][1])
        self.assertEqual(json.loads(sent[0][0])["totals"]["passed_by_qa"], 2)
        self.assertTrue(sent[1][1])

        httpd = viewer.KanbanServer(self.board, 0)
        import threading
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            port = httpd.server_address[1]
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qa-metrics?project=beta") as r:
                body = json.loads(r.read().decode("utf-8"))
            self.assertTrue(body["ok"])
            self.assertEqual(body["totals"]["manual_approvals"], 1)
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/qa-metrics?since=nope")
            self.assertEqual(cm.exception.code, 400)
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
