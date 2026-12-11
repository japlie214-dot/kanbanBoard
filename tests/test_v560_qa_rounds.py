#!/usr/bin/env python3
"""tests/test_v560_qa_rounds.py - delta re-review and round cap (v5.6 T003): positive + Pluto negative cases."""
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
import kb_qa_metrics
import kb_qa_rounds as qr

def answer_open_findings(ref, board):
    """T004: a worker answers the last rejection's blocking findings before going back to verify."""
    import kb_history
    import kb_qa_outcomes
    open_ids = kb_qa_outcomes.missing_outcomes(kb_history.read_history(kb.full_ref(kb.resolve_ref(ref, board), board), board))
    status = kb.parse_frontmatter(kb.resolve_ref(ref, board).read_text(encoding="utf-8"))[0].get("status")
    if open_ids and status == "build":  # answers belong to the rework round
        kb.api_checkpoint(ref, board=board, finding_outcomes={i: {"outcome": "fixed"} for i in open_ids})


BUG = {"id": "F1", "severity": "P1", "category": "correctness", "file": "src/app.py", "line": 3,
       "summary": "Wrong total", "failure_scenario": "cart of 2 items -> total of 1 item"}


class RoundContextUnitTests(unittest.TestCase):
    def test_first_round_has_no_context(self):
        self.assertEqual(qr.round_context([]), {"round": 1})

    def test_pre_56_history_reviews_everything(self):
        hist = [{"actor": "w", "from": "build", "to": "verify"},
                {"actor": "kb-qa", "from": "verify", "to": "build", "note": "[QA REJECTED] x"},
                {"actor": "w", "from": "build", "to": "verify"}]
        ctx = qr.round_context(hist)
        self.assertEqual(ctx["round"], 2)
        self.assertIsNone(ctx["changed_since_last_round"])
        self.assertIsNone(ctx["previous_findings"])

    def test_board_settings(self):
        with tempfile.TemporaryDirectory() as d:
            board = Path(d)
            self.assertEqual(qr.board_settings(board)["max_rounds"], 3)
            (board / "QA.md").write_text("---\nmax_rounds: 2\n---\n# House rules\n", encoding="utf-8")
            self.assertEqual(qr.board_settings(board)["max_rounds"], 2)
            for bad in ("0", "99", "two"):
                (board / "QA.md").write_text(f"---\nmax_rounds: {bad}\n---\n", encoding="utf-8")
                self.assertEqual(qr.board_settings(board)["max_rounds"], 3, bad)
            (board / "QA.md").write_text("no frontmatter\nmax_rounds: 1\n", encoding="utf-8")
            self.assertEqual(qr.board_settings(board)["max_rounds"], 3)

    def test_guidance_and_intent(self):
        self.assertIsNone(qr.guidance(1, 3))
        self.assertIn("changed_since_last_round", qr.guidance(2, 3))
        self.assertIn("This is the cap round", qr.guidance(3, 3))
        past = qr.guidance(4, 3)
        self.assertIn("past the round cap (round 4 of max_rounds=3)", past)
        self.assertNotIn("This is the cap round", past)
        self.assertTrue(qr.has_intent_line("Bug again.\nIntent: still matches Outcome"))
        self.assertFalse(qr.has_intent_line("Bug again, intentionally vague"))
        self.assertFalse(qr.has_intent_line("Bug again.\nIntent:"))  # C195 F4: empty label
        self.assertFalse(qr.has_intent_line("Bug again.\nIntent:   \nnext line"))

    def test_pluto_snapshot_never_reads_outside_workspace(self):
        """C195 F1: '../' and absolute paths hashed files outside the workspace."""
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            ws = base / "ws"
            (ws / "src").mkdir(parents=True)
            (ws / "src" / "ok.py").write_text("ok\n", encoding="utf-8")
            secret = base / "outside" / "secret.txt"
            secret.parent.mkdir()
            secret.write_text("top secret\n", encoding="utf-8")
            snap = qr.snapshot(ws, ["src/ok.py", "../outside/secret.txt", str(secret),
                                    "src/../../outside/secret.txt", "src\\ok.py"])
            self.assertEqual(len(snap["src/ok.py"]), 16)
            for key in ("../outside/secret.txt", secret.as_posix(), "src/../../outside/secret.txt"):
                self.assertEqual(snap[key], qr.OUTSIDE, key)
            self.assertNotIn(qr.snapshot(base, ["outside/secret.txt"])["outside/secret.txt"], (qr.OUTSIDE, qr.MISSING))


class RoundFlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_rounds_"))
        self.board = self.dir / "board"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "app.py").write_text("v1\n", encoding="utf-8")
        (self.dir / "src" / "util.py").write_text("u1\n", encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir)})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create("demo/core/T001", "Rounds", self.board)["ref"]
        kb.api_ticket_edit(
            self.ref, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
            plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
            prove="```bash\npytest\n```",
        )
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self._submit(["src/app.py", "src/util.py"])

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _submit(self, files):
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=files, board=self.board)
        answer_open_findings(self.ref, self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def _reject(self, note="bug"):
        qa = kb.api_qa_start(self.ref, self.board)
        return qa, kb.api_qa_reject(self.ref, qa["qa_nonce"], note, self.board, findings=[BUG])

    def _meta(self):
        return kb.parse_frontmatter(Path(kb.resolve_ref(self.ref, self.board)).read_text(encoding="utf-8"))[0]

    def test_verify_records_file_fingerprints(self):
        entry = [e for e in kb_history.read_history(self.ref, self.board) if e.get("to") == "verify"][-1]
        self.assertEqual(set(entry["file_hashes"]), {"src/app.py", "src/util.py"})
        self.assertEqual(len(entry["file_hashes"]["src/app.py"]), 16)

    def test_round_two_gets_changed_files_and_previous_findings(self):
        self._reject()
        (self.dir / "src" / "app.py").write_text("v2\n", encoding="utf-8")
        (self.dir / "src" / "new.py").write_text("n\n", encoding="utf-8")
        self._submit(["src/app.py", "src/new.py"])
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa["qa_round"], 2)
        ctx = qa["round_context"]
        self.assertEqual(ctx["previous_verdict"], "reject")
        self.assertEqual(ctx["previous_findings"][0]["id"], "F1")
        self.assertEqual(ctx["changed_since_last_round"], ["src/app.py", "src/new.py"])
        self.assertEqual(ctx["new_files"], ["src/new.py"])
        self.assertEqual(ctx["dropped_files"], [])  # declared files accumulate; unchanged util.py is not listed
        self.assertIn("rule on every previous finding", qa["review_guidance"])

    def test_unchanged_resubmission_reports_no_changes(self):
        self._reject()
        self._submit(["src/app.py", "src/util.py"])
        self.assertEqual(kb.api_qa_start(self.ref, self.board)["round_context"]["changed_since_last_round"], [])

    def _cycle(self):  # a rejection already returned the ticket to build
        self._submit(["src/app.py"])

    def test_cap_parks_ticket_as_blocked_for_arbiter(self):
        self._reject()
        self._cycle()
        self._reject()
        self._cycle()
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual((qa["qa_round"], qa["max_rounds"]), (3, 3))
        self.assertIn("Intent:", qa["review_guidance"])
        res = kb.api_qa_reject(self.ref, qa["qa_nonce"], "Same bug.\nIntent: still matches Outcome", self.board,
                               findings=[BUG])
        self.assertEqual((res["to"], res["arbiter_required"]), ("blocked", True))
        self.assertIn("[ROUND CAP 3/3]", res["note"])
        meta = self._meta()
        self.assertEqual((meta["status"], str(meta["arbiter_required"]).lower()), ("blocked", "true"))
        last = kb_history.read_history(self.ref, self.board)[-1]
        self.assertEqual((last["verdict"], last["qa_round"], last["arbiter_required"]), ("reject", 3, True))
        row = [r for r in kb_qa_metrics.compute(self.board)["longest_loops"] if r["ref"] == self.ref][0]
        self.assertEqual(row["rounds"], 3)

    def test_unblocked_after_cap_reports_past_cap_and_approval_clears_flag(self):
        (self.board / "QA.md").write_text("---\nmax_rounds: 1\n---\n", encoding="utf-8")
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_qa_reject(self.ref, qa["qa_nonce"], "bug\nIntent: matches Outcome", self.board, findings=[BUG])
        with self.assertRaises(PermissionError):  # T009: a parked ticket only leaves through the arbiter
            self._submit(["src/app.py"])
        # The arbiter sends it back for one final round; that round is past the cap.
        st = kb.api_qa_start(self.ref, self.board, arbiter=True)
        arb_ev = self.dir / "arbiter.md"
        arb_ev.write_text("## Arbiter Decision\nfinal round\n## Findings Ruled\nF1 upheld\n## Prove Re-run\nn/a\n"
                          f"QA.md sha256:{st['qa_rules']['sha256'][:12]}\n", encoding="utf-8")
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 stands; fix it in one last round.",
                            self.board, evidence_path=str(arb_ev), final_fixes=["F1"])
        self._submit(["src/app.py"])  # rejection unchecked A2; re-prove and resubmit
        qa2 = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa2["qa_round"], 2)
        self.assertEqual(qa2["final_fixes"]["ids"], ["F1"])
        self.assertIn("past the round cap", qa2["review_guidance"])
        ev = self.dir / "qa.md"
        ev.write_text("# QA\nVerdict: PASS\n## Process & Checkpoint Audit\nA1 A2 verified.\n## Diff Review\nok\n"
                      "## Living Architecture\nok\n## Positive Tests\nPASS\n## Negative Discriminator Tests\nPASS\n"
                      f"Board rules: QA.md sha256:{qa2['qa_rules']['sha256'][:12]}\n",
                      encoding="utf-8")
        app = kb.api_qa_approve(self.ref, qa2["qa_nonce"], str(ev), "fixed", self.board, findings=[])
        self.assertEqual(app["to"], "done")
        self.assertNotIn("arbiter_required", self._meta())  # C195 F3: flag cleared on approval

    def test_pluto_empty_intent_label_is_refused_at_cap(self):
        (self.board / "QA.md").write_text("---\nmax_rounds: 1\n---\n", encoding="utf-8")
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError):
            kb.api_qa_reject(self.ref, qa["qa_nonce"], "bug\nIntent:", self.board, findings=[BUG])
        self.assertEqual(self._meta()["status"], "verify")

    def test_pluto_cap_without_intent_is_refused_and_nonce_survives(self):
        (self.board / "QA.md").write_text("---\nmax_rounds: 1\n---\n", encoding="utf-8")
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa["max_rounds"], 1)
        with self.assertRaises(ValueError) as cm:
            kb.api_qa_reject(self.ref, qa["qa_nonce"], "bug", self.board, findings=[BUG])
        self.assertIn("Intent:", str(cm.exception))
        self.assertEqual(self._meta()["status"], "verify")
        res = kb.api_qa_reject(self.ref, qa["qa_nonce"], "bug\nIntent: ok", self.board, findings=[BUG])
        self.assertEqual(res["to"], "blocked")

    def test_below_cap_rejection_still_returns_to_build(self):
        _, res = self._reject()
        self.assertEqual(res["to"], "build")
        self.assertNotIn("arbiter_required", res)
        self.assertNotIn("arbiter_required", self._meta())


if __name__ == "__main__":
    unittest.main()
