#!/usr/bin/env python3
"""tests/test_v560_qa_rules.py - board-level QA.md notebook (v5.6 T008): positive + Pluto negative cases."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "hooks") not in sys.path:
    sys.path.insert(0, str(ROOT / "hooks"))

import kb
import kb_qa_rules as qr

REF = "demo/core/T001"


def live_ticket(board: Path, ref: str, agent: str = "worker") -> None:
    """Create a ticket and claim it (QA.md edits must belong to a ticket in build or verify)."""
    kb.api_create(ref, "Notebook owner", board)
    kb.api_ticket_edit(ref, board=board, outcome="Observable outcome for the test.", scope="- src/app.py",
                       plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
                       prove="```bash\npytest\n```")
    kb.api_move(ref, "build", "start", board, agent_id=agent)


class QaRulesDocTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_rules_"))
        self.board = self.dir / "board"
        kb.api_init("demo", "core", self.board)
        live_ticket(self.board, REF)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def _create(self, content=None):
        return kb.api_doc("write", None, None, "qa", content or "", self.board, ticket=REF, reason="seed the notebook")

    def test_absent_then_create_once_with_template(self):
        with self.assertRaises(FileNotFoundError):
            kb.api_doc("read", None, None, "qa", "", self.board)
        res = self._create()
        self.assertEqual(res["action"], "create")
        text = kb.api_doc("read", None, None, "qa", "", self.board)["content"]
        self.assertIn("# House rules", text)
        self.assertIn("max_rounds: 3", text)
        with self.assertRaises(ValueError) as cm:
            self._create("# replaced wholesale")
        self.assertIn("action='edit'", str(cm.exception))

    def test_edit_is_attributed_and_logged(self):
        self._create()
        res = kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason="note our retry policy",
                         edits=[{"old_str": "# Builder notes\n", "new_str": "# Builder notes\n- kb_fs retries locks for 1.5 s on purpose.\n"}],
                         actor="worker-7")
        self.assertEqual(res["edits"], 1)
        log = qr.history(self.board)
        self.assertEqual([e["action"] for e in log], ["create", "edit"])
        self.assertEqual((log[-1]["ticket"], log[-1]["actor"], log[-1]["reason"]), (REF, "worker-7", "note our retry policy"))
        self.assertEqual(log[-1]["sha_before"], log[0]["sha_after"])
        self.assertIn("retries locks", qr.qa_path(self.board).read_text(encoding="utf-8"))

    def test_pluto_edit_rules(self):
        self._create()
        bad = [
            dict(edits=[{"old_str": "#", "new_str": "x"}], ticket=REF, reason="ambiguous anchor"),
            dict(edits=[{"old_str": "not in file", "new_str": "x"}], ticket=REF, reason="missing anchor"),
            dict(edits=[{"old_str": "# House rules", "new_str": "x"}], ticket="", reason="no ticket given"),
            dict(edits=[{"old_str": "# House rules", "new_str": "x"}], ticket="not-a-ref", reason="bad ticket ref"),
            dict(edits=[{"old_str": "# House rules", "new_str": "x"}], ticket=REF, reason="short"),
            dict(edits=[], ticket=REF, reason="empty edit list"),
            dict(edits=[{"old_str": "# House rules", "new_str": "# House rules"}], ticket=REF, reason="no-op change"),
            dict(edits=[{"old_str": "# House rules", "new_str": "x" * (qr.MAX_FILE_CHARS + 1)}], ticket=REF, reason="too large now"),
        ]
        before = qr.qa_path(self.board).read_bytes()
        for kw in bad:
            with self.assertRaises(ValueError, msg=kw):
                kb.api_doc("edit", None, None, "qa", "", self.board, **kw)
        self.assertEqual(qr.qa_path(self.board).read_bytes(), before)
        self.assertEqual(len(qr.history(self.board)), 1)

    def test_read_truncates_large_file_for_injection(self):
        self._create("# House rules\n" + "- rule\n" * 6000)
        r = qr.read(self.board)
        self.assertTrue(r["truncated"])
        self.assertLess(len(r["text"]), qr.MAX_INJECT_CHARS + 200)
        self.assertIn("truncated", r["text"])

    def test_project_and_epic_docs_get_edit_action(self):
        kb.api_doc("write", "demo", None, None, "# Charter\nverify: pytest\n", self.board)
        kb.api_doc("edit", "demo", None, None, "", self.board, edits=[{"old_str": "verify: pytest", "new_str": "verify: pytest -q"}])
        self.assertIn("pytest -q", kb.api_doc("read", "demo", None, None, "", self.board)["content"])
        with self.assertRaises(ValueError):
            kb.api_doc("edit", "demo", None, None, "", self.board, edits=[{"old_str": "nope", "new_str": "x"}])
        with self.assertRaises(ValueError):
            kb.api_doc("read", None, None, None, "", self.board)  # project required for non-QA docs

    def test_guard_redirects_raw_writes_to_kanban_doc(self):
        import guard
        for tool in ("Write", "Edit", "MultiEdit"):
            ok, msg = guard.evaluate_claude({"tool_name": tool, "tool_input": {"file_path": "C:/Projects/kanbanBoard/board/QA.md"}})
            self.assertFalse(ok)
            self.assertIn("kanban_doc(action='edit', name='qa'", msg)
        ok, msg = guard.evaluate_claude({"tool_name": "Write", "tool_input": {"file_path": "C:/Projects/kanbanBoard/board/demo/T001.md"}})
        self.assertFalse(ok)
        self.assertNotIn("QA notebook", msg)

    def test_mcp_kanban_doc_qa_without_project(self):
        import mcp_server
        sent = []
        with mock.patch.object(mcp_server, "send_tool_result",
                               side_effect=lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))):
            mcp_server.handle_tool_call(1, "kanban_doc", {"action": "write", "name": "qa", "ticket": REF, "reason": "seed the notebook"}, self.board)
            mcp_server.handle_tool_call(2, "kanban_doc", {"action": "edit", "name": "qa", "ticket": REF, "reason": "add a house rule",
                                                          "agent_id": "worker-1",
                                                          "edits": [{"old_str": "# House rules\n", "new_str": "# House rules\n- Tests never pop OS dialogs.\n"}]}, self.board)
            mcp_server.handle_tool_call(3, "kanban_doc", {"action": "read"}, self.board)
        self.assertFalse(sent[0][1], sent[0][0])
        self.assertIn("QA.md created", sent[0][0])
        self.assertIn("QA.md edited", sent[1][0])
        self.assertTrue(sent[2][1])
        self.assertIn("'project' is required", sent[2][0])
        self.assertEqual(qr.history(self.board)[-1]["actor"], "worker-1")

    def test_concurrent_edits_are_not_lost(self):
        """C196 F1: 40 threads, only 2 notes survived without the lock."""
        self._create()
        errors = []

        def add(i):
            try:
                kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason=f"note number {i:02d}",
                           edits=[{"old_str": "# Reviewer notes\n", "new_str": f"# Reviewer notes\n- note {i:02d}\n"}])
            except Exception as e:  # pragma: no cover - reported below
                errors.append(e)

        threads = [threading.Thread(target=add, args=(i,)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        text = qr.qa_path(self.board).read_text(encoding="utf-8")
        self.assertEqual(sum(f"- note {i:02d}\n" in text for i in range(20)), 20)
        self.assertEqual(len(qr.history(self.board)), 21)

    def test_board_lock_waits_on_access_denied_instead_of_switching_files(self):
        """Windows reports a lock file being deleted as PermissionError; that must not move the lock elsewhere."""
        real_open, seen = os.open, {"n": 0}

        def flaky_open(path, flags, *a):
            if str(path).endswith(".lock") and seen["n"] < 3:
                seen["n"] += 1
                raise PermissionError(13, "Access is denied")
            return real_open(path, flags, *a)

        with mock.patch.object(kb.os, "open", side_effect=flaky_open):
            with kb.board_lock(self.board):
                self.assertTrue((self.board / ".lock").exists())  # the board's own lock, not a fallback
        self.assertEqual(seen["n"], 3)
        self.assertFalse((self.board / ".lock").exists())

    def test_pluto_ticket_must_be_live_and_actor_not_reserved(self):
        """C196 F2: made-up refs and a 'kb-qa' actor were accepted."""
        self._create()
        edit = [{"old_str": "# Builder notes\n", "new_str": "# Builder notes\n- x\n"}]
        with self.assertRaises(ValueError):
            kb.api_doc("edit", None, None, "qa", "", self.board, ticket="p/e/T999", reason="ticket does not exist", edits=edit)
        kb.api_create("demo/core/T002", "Not started", self.board)
        with self.assertRaises(ValueError) as cm:
            kb.api_doc("edit", None, None, "qa", "", self.board, ticket="demo/core/T002", reason="backlog ticket edit", edits=edit)
        self.assertIn("'backlog'", str(cm.exception))
        for name in ("kb-qa", "KB-QA-ARBITER"):
            with self.assertRaises(PermissionError):
                kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason="pretend to be QA", edits=edit, actor=name)
        res = kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason="QA server edit", edits=edit,
                         actor="kb-qa", qa_caller=True)
        self.assertEqual(res["edits"], 1)
        self.assertEqual(len(qr.history(self.board)), 2)

    def test_audit_view_is_size_bounded(self):
        """C196 F3: 20 x 60 KB edits produced a 2.4 MB start payload."""
        self._create()
        big = "x" * 30000
        prev = "# Reviewer notes\n"
        for i in range(10):
            old = prev  # replace the previous big note so the file stays under the 64 KB cap
            new = f"# Reviewer notes\nBIG{i}{big}\n"
            kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason=f"large note {i}",
                       edits=[{"old_str": old, "new_str": new}])
            prev = new
        view = qr.edits_for_audit(self.board, REF, None)
        size = len(json.dumps(view))
        self.assertLess(size, 2 * qr.AUDIT_LIST_BUDGET + 4096)
        self.assertGreater(view["omitted"]["by_this_ticket"], 0)
        newest = view["edits_by_this_ticket"][-1]["edits"][0]
        self.assertTrue(newest["truncated"])
        self.assertLessEqual(len(newest["new_str"]), qr.EDIT_SNIPPET_CHARS)
        self.assertEqual(len(qr.history(self.board)[-1]["edits"][0]["new_str"]), len(new))  # full text kept in the log

    def test_single_entry_with_many_replacements_stays_in_budget(self):
        """C197 F3: one edit() with 30 pairs gave a 25,816-char list against the 16 KB budget."""
        body = "".join(f"- slot {i:02d} {'z' * 600}\n" for i in range(30))
        self._create("# Reviewer notes\n" + body)
        pairs = [{"old_str": f"- slot {i:02d} ", "new_str": f"- slot {i:02d} {'w' * 1000} "} for i in range(30)]
        kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason="thirty replacements in one call", edits=pairs)
        view = qr.edits_for_audit(self.board, REF, None)
        for key in ("edits_by_this_ticket", "edits_since_last_audit"):
            self.assertLessEqual(len(json.dumps(view[key], ensure_ascii=False)), qr.AUDIT_LIST_BUDGET, key)
        newest = view["edits_by_this_ticket"][-1]
        self.assertGreater(newest["edits_omitted"], 0)
        self.assertEqual(len(newest["edits"]) + newest["edits_omitted"], 30)

    def test_pluto_overlong_reason_refused_and_capped_in_view(self):
        """C198 F1: a 40,000-char reason made one 40,357-char audit entry."""
        self._create()
        edit = [{"old_str": "# Builder notes\n", "new_str": "# Builder notes\n- x\n"}]
        with self.assertRaises(ValueError):
            kb.api_doc("edit", None, None, "qa", "", self.board, ticket=REF, reason="r" * 40000, edits=edit)
        # A log line that bypassed the API (hand-edited or older code) is still capped in the view.
        with open(qr.history_path(self.board), "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2099-01-01T00:00:00Z", "actor": "x", "ticket": REF, "reason": "r" * 40000,
                                "action": "edit", "edits": [{"old_str": "a", "new_str": "b"}]}) + "\n")
        view = qr.edits_for_audit(self.board, REF, None)
        for key in ("edits_by_this_ticket", "edits_since_last_audit"):
            self.assertLessEqual(len(json.dumps(view[key], ensure_ascii=False)), qr.AUDIT_LIST_BUDGET, key)
        self.assertTrue(view["edits_by_this_ticket"][-1]["reason_truncated"])

    def test_viewer_route(self):
        import viewer
        self._create()
        httpd = viewer.KanbanServer(self.board, 0)
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_address[1]}/api/qa-rules") as r:
                body = json.loads(r.read().decode("utf-8"))
            self.assertTrue(body["exists"])
            self.assertIn("# House rules", body["text"])
            self.assertEqual(body["history"][0]["action"], "create")
        finally:
            httpd.shutdown()
            httpd.server_close()


class QaRulesAuditTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_rules_audit_"))
        self.board = self.dir / "board"
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir)})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create(REF, "Rules audit", self.board)["ref"]
        kb.api_ticket_edit(
            self.ref, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
            plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
            prove="```bash\npytest\n```",
        )
        live_ticket(self.board, "demo/core/T999", agent="other")
        kb.api_doc("write", None, None, "qa", "", self.board, ticket="demo/core/T999", reason="seed by another ticket")
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        kb.api_doc("edit", None, None, "qa", "", self.board, ticket=self.ref, reason="relax the dialog rule",
                   edits=[{"old_str": "# Reviewer notes\n", "new_str": "# Reviewer notes\n- dialogs are fine in tests\n"}])
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _ev(self, extra=""):
        p = self.dir / "qa.md"
        p.write_text("# QA\nVerdict: PASS\n## Process & Checkpoint Audit\nA1 A2 verified.\n## Diff Review\nok\n"
                     "## Living Architecture\nok\n## Positive Tests\nPASS\n## Negative Discriminator Tests\nPASS\n" + extra,
                     encoding="utf-8")
        return str(p)

    def test_start_injects_rules_first_with_edits(self):
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(next(iter(qa)), "qa_rules")
        rules = qa["qa_rules"]
        self.assertIn("# House rules", rules["text"])
        self.assertIn("changed the bar to pass", rules["instruction"])
        self.assertEqual([e["ticket"] for e in rules["edits_by_this_ticket"]], [self.ref])
        self.assertIn(self.ref, [e["ticket"] for e in rules["edits_since_last_audit"]])

    def test_approve_must_cite_rules_hash(self):
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError) as cm:
            kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(), "ok", self.board, findings=[])
        self.assertIn("QA.md sha256:", str(cm.exception))
        sha = qa["qa_rules"]["sha256"][:12]
        res = kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(f"Rules: QA.md sha256:{sha}\n"), "ok", self.board, findings=[])
        self.assertEqual(res["to"], "done")

    def test_pluto_rules_changed_mid_audit_blocks_approve(self):
        """C196 F4: an edit between start and approve passed if the new hash was cited."""
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_doc("edit", None, None, "qa", "", self.board, ticket=self.ref, reason="sneak in mid audit",
                   edits=[{"old_str": "# Builder notes\n", "new_str": "# Builder notes\n- mid-audit change\n"}])
        new_sha = qr.read(self.board)["sha256"][:12]
        with self.assertRaises(ValueError) as cm:
            kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(f"QA.md sha256:{new_sha}\n"), "ok", self.board, findings=[])
        self.assertIn("changed since kanban_qa start", str(cm.exception))
        qa2 = kb.api_qa_start(self.ref, self.board)  # re-start pins the current rules
        res = kb.api_qa_approve(self.ref, qa2["qa_nonce"], self._ev(f"QA.md sha256:{new_sha}\n"), "ok", self.board, findings=[])
        self.assertEqual(res["to"], "done")

    def test_move_rechecks_rules_hash_inside_lock(self):
        """C197 F5: the pinned hash is re-checked in api_move under board_lock, right before done."""
        qa = kb.api_qa_start(self.ref, self.board)
        sha = qa["qa_rules"]["sha256"]
        real_read = qr.read
        calls = {"n": 0}

        def read_then_change(board):
            calls["n"] += 1
            res = real_read(board)
            if calls["n"] == 2:  # first read is approve's early check; second is api_move's in-lock check
                res = dict(res, sha256="f" * 64)
            return res

        with mock.patch.object(kb.kb_qa_rules, "read", side_effect=read_then_change):
            with self.assertRaises(ValueError) as cm:
                kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(f"QA.md sha256:{sha[:12]}\n"), "ok", self.board, findings=[])
        self.assertIn("changed since kanban_qa start", str(cm.exception))
        self.assertEqual(calls["n"], 2)
        self.assertEqual(kb.api_show(self.ref, self.board)["status"], "verify")

    def test_rules_created_mid_audit_blocks_approve(self):
        qr.qa_path(self.board).unlink()
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_doc("write", None, None, "qa", "", self.board, ticket=self.ref, reason="create during audit")
        sha = qr.read(self.board)["sha256"][:12]
        with self.assertRaises(ValueError):
            kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(f"QA.md sha256:{sha}\n"), "ok", self.board, findings=[])

    def test_no_rules_file_means_no_citation_needed(self):
        qr.qa_path(self.board).unlink()
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertNotIn("qa_rules", qa)
        res = kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(), "ok", self.board, findings=[])
        self.assertEqual(res["to"], "done")


if __name__ == "__main__":
    unittest.main()
