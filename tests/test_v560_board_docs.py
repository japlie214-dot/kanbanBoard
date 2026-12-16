#!/usr/bin/env python3
"""tests/test_v560_board_docs.py - when to write project.md, epic.md and QA.md (v5.6 T011): positive + Pluto cases."""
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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb
import kb_doc_hints as dh
import kb_epic
import mcp_server

F = {"id": "F1", "severity": "P1", "category": "test-fidelity", "file": "src/app.py", "line": 3,
     "summary": "Mock guesses the API shape", "failure_scenario": "real API returns a list -> crash"}
VERIFY_MD = "# demo\n\n## Verify\n```bash\npytest -q\n```\n"


class HintUnitTests(unittest.TestCase):
    def test_has_verify_commands(self):
        self.assertTrue(dh.has_verify_commands(VERIFY_MD))
        self.assertTrue(dh.has_verify_commands("## Testing\nRun `npm test` before pushing.\n"))
        for text in ("# demo\nNo commands here.\n",
                     "## Gates\n- Proof gate (`in-progress -> verify`)\n",       # verify word, but not a verify section
                     "## Verify\nJust run the tests.\n## Other\n`x y`\n",         # code belongs to another section
                     ""):
            self.assertFalse(dh.has_verify_commands(text), text)

    def test_epic_summary_only(self):
        self.assertTrue(dh.epic_is_summary_only("# Epic\nShip the cart.\n", "Ship the cart."))
        self.assertTrue(dh.epic_is_summary_only("", "Ship the cart."))
        self.assertFalse(dh.epic_is_summary_only(
            "# Epic\nShip the cart.\n## Contracts\n- totals are computed per line; rounding happens once at the end of the cart\n",
            "Ship the cart."))

    def test_reviewer_note_hint_threshold_and_suppression(self):
        self.assertIsNone(dh.reviewer_note_hint("demo", "core", {"test-fidelity": 2}, ["test-fidelity"], ""))
        self.assertIn("test-fidelity x3", dh.reviewer_note_hint("demo", "core", {"test-fidelity": 3}, ["test-fidelity"], ""))
        self.assertIsNone(dh.reviewer_note_hint("demo", "core", {"unstructured": 9}, ["unstructured"], ""))
        noted = "- test-fidelity: pin a golden fixture\n"
        self.assertIsNone(dh.reviewer_note_hint("demo", "core", {"test-fidelity": 5}, ["test-fidelity"], noted))


class HintFlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_docs_"))
        self.board = self.dir / "board"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "app.py").write_text("v1\n", encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir), "KANBAN_QA_SECRET": "",
                                                "KANBAN_QA_SECRET_FILE": str(self.dir / "no-secret")})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.sent = []
        self.patch = mock.patch.object(mcp_server, "send_tool_result",
                                       side_effect=lambda req_id, text, is_error=False, extra_result=None: self.sent.append((text, is_error)))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _ticket(self, n):
        ref = kb.api_create(f"demo/core/T{n:03d}", f"Work {n}", self.board)["ref"]
        kb.api_ticket_edit(ref, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
                           plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
                           prove="```bash\npytest\n```")
        kb.api_move(ref, "build", "start", self.board, agent_id="worker")
        kb.api_checkpoint(ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        return ref

    def _call(self, name, args):
        mcp_server.handle_tool_call(len(self.sent) + 1, name, args, self.board)
        return self.sent[-1]

    def test_move_to_verify_suggests_builder_note_only_there(self):
        ref = self._ticket(1)
        text, err = self._call("kanban_move", {"ref": ref, "status": "verify"})
        self.assertFalse(err, text)
        self.assertIn("Builder note", text)
        self.assertIn("project='demo', epic='core'", text)  # notes go to this epic's epic.md
        self.assertNotIn("name='qa'", text)  # QA.md holds House rules only
        ref2 = kb.api_create("demo/core/T002", "Other", self.board)["ref"]
        kb.api_ticket_edit(ref2, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
                           plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
                           prove="```bash\npytest\n```")
        text, _ = self._call("kanban_move", {"ref": ref2, "status": "build", "agent_id": "worker"})
        self.assertNotIn("Builder note", text)  # Pluto: not on other moves

    def test_third_rejection_of_a_category_asks_for_reviewer_note(self):
        texts = []
        for n in (1, 2, 3):
            ref = self._ticket(n)
            kb.api_move(ref, "verify", "ready", self.board)
            qa = kb.api_qa_start(ref, self.board)
            with mock.patch.object(mcp_server.kb_qa_otp, "passkey_role", return_value=("qa", "")):
                text, err = self._call("kanban_qa", {"action": "reject", "ref": ref, "qa_passkey": "x", "qa_nonce": qa["qa_nonce"],
                                                     "note": "mock guesses shape", "findings": [F]})
            self.assertFalse(err, text)
            texts.append(text)
        self.assertNotIn("Reviewer note", texts[0])
        self.assertNotIn("Reviewer note", texts[1])
        self.assertIn("Reviewer note", texts[2])
        self.assertIn("test-fidelity x3", texts[2])

    def test_epic_complete_asks_for_project_md_update(self):
        text, err = self._call("kanban_project", {"action": "epic_complete", "project": "demo", "epic": "core"})
        self.assertFalse(err, text)
        self.assertIn("Update project.md", json.loads(text)["next_step"])
        text, _ = self._call("kanban_project", {"action": "epic_reopen", "project": "demo", "epic": "core"})
        self.assertNotIn("next_step", json.loads(text))

    def test_lint_warnings_fire_and_clear(self):
        warn = kb.api_lint(self.board)["warnings"]
        self.assertTrue(any("demo/project.md: no verify commands" in w for w in warn), warn)
        kb.api_doc("write", "demo", None, None, VERIFY_MD, self.board)
        self.assertFalse(any("no verify commands" in w for w in kb.api_lint(self.board)["warnings"]))

        self.assertFalse(any("epic.md" in w for w in kb.api_lint(self.board)["warnings"]))  # active epic: no warning
        kb_epic.set_epic_state(self.board, "demo", "core", "completed")
        self.assertTrue(any("demo/core/epic.md: completed epic holds only its summary" in w
                            for w in kb.api_lint(self.board)["warnings"]))
        meta, body = kb_epic.read_epic_meta(self.board, "demo", "core")
        kb_epic_path = kb_epic.epic_md_path(self.board, "demo", "core")
        kb_epic_path.write_text(kb_epic.render_frontmatter(meta, body + "\n## Contracts\n- totals per line; one rounding step at the end of the cart\n"),
                                encoding="utf-8")
        self.assertFalse(any("epic.md" in w for w in kb.api_lint(self.board)["warnings"]))

    def test_skill_has_board_documents_table(self):
        skill = (ROOT / "skills" / "kanban" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## Board documents", skill)
        for doc in ("project.md", "epic.md", "QA.md"):
            self.assertIn(f"`{doc}`", skill)


if __name__ == "__main__":
    unittest.main()
