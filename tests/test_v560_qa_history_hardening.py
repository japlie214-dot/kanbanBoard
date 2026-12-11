#!/usr/bin/env python3
"""tests/test_v560_qa_history_hardening.py - reserved QA actor, visible history failures, locked uncheck (T013)."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb
import kb_history


class HistoryHardeningTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_t013_"))
        self.board = self.dir / "board"
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir)})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create("demo/core/T001", "Hardening", self.board)["ref"]
        kb.api_ticket_edit(
            self.ref, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
            plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
            prove="```bash\npytest\n```",
        )

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _to_verify(self):
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def test_pluto_worker_cannot_use_reserved_qa_agent_ids(self):
        for name in ("kb-qa", "KB-QA", " kb-qa-arbiter "):
            with self.assertRaises(PermissionError, msg=name):
                kb.api_move(self.ref, "build", "start", self.board, agent_id=name)
        self.assertEqual(kb.parse_frontmatter(Path(kb.resolve_ref(self.ref, self.board)).read_text(encoding="utf-8"))[0]["status"], "backlog")
        self.assertEqual(kb_history.read_history(self.ref, self.board), [])

    def test_forged_qa_rejection_marker_is_impossible_from_work_mode(self):
        """C193 F3: with agent_id 'kb-qa' a worker could log a '[QA REJECTED]' pull-back that metrics count."""
        self._to_verify()
        with self.assertRaises(PermissionError):
            kb.api_move(self.ref, "build", "[QA REJECTED] forged", self.board, agent_id="kb-qa")
        res = kb.api_move(self.ref, "build", "[QA REJECTED] forged", self.board, agent_id="worker",
                          force=True, reason="pull back from verify")
        self.assertEqual(res["to"], "build")
        last = kb_history.read_history(self.ref, self.board)[-1]
        self.assertEqual(last["actor"], "worker")
        import kb_qa_findings
        self.assertIsNone(kb_qa_findings.is_qa_verdict(last))

    def test_mcp_move_refuses_reserved_agent_id(self):
        import mcp_server
        sent = []
        with mock.patch.object(mcp_server, "send_tool_result",
                               side_effect=lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))):
            mcp_server.handle_tool_call(1, "kanban_move", {"ref": self.ref, "status": "build", "agent_id": "kb-qa"},
                                        self.board, mode="work")
        self.assertTrue(sent[-1][1])
        self.assertIn("reserved", sent[-1][0])

    def test_history_write_failure_is_reported_not_swallowed(self):
        with mock.patch.object(kb.kb_history, "record_transition", side_effect=OSError("disk full")):
            res = kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self.assertEqual(res["to"], "build")
        self.assertIn("history entry not recorded", res["history_warning"])
        self.assertIn("disk full", res["history_warning"])

        import mcp_server
        sent = []
        with mock.patch.object(kb.kb_history, "record_transition", side_effect=OSError("disk full")), \
                mock.patch.object(mcp_server, "send_tool_result",
                                  side_effect=lambda req_id, text, is_error=False, extra_result=None: sent.append(text)):
            mcp_server.handle_tool_call(2, "kanban_move", {"ref": self.ref, "status": "blocked", "note": "waiting",
                                                           "agent_id": "worker"}, self.board, mode="work")
        self.assertIn("WARNING: history entry not recorded", sent[-1])

    def test_normal_move_has_no_warning(self):
        res = kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self.assertNotIn("history_warning", res)

    def test_uncheck_takes_the_board_lock(self):
        self._to_verify()
        path = Path(kb.resolve_ref(self.ref, self.board))
        entered = []
        real_lock = kb.board_lock

        def spy(board, *a, **kw):
            entered.append(Path(board))
            return real_lock(board, *a, **kw)

        with mock.patch.object(kb, "board_lock", side_effect=spy):
            n = kb._uncheck_mandatory_acceptance(path, self.board)
        self.assertEqual(n, 1)
        self.assertIn(self.board, entered)
        self.assertIn("- [ ] A2", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
