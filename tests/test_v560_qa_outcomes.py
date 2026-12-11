#!/usr/bin/env python3
"""tests/test_v560_qa_outcomes.py - worker outcomes per finding + kb-qa rulings (v5.6 T004): positive + Pluto cases."""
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
import kb_qa_outcomes as qo

F1 = {"id": "F1", "severity": "P1", "category": "correctness", "file": "src/app.py", "line": 3,
      "summary": "Wrong total", "failure_scenario": "cart of 2 items -> total of 1 item"}
F2 = dict(F1, id="F2", category="test-fidelity", summary="Mock guesses the API shape")
F3 = dict(F1, id="F3", category="outcome", summary="Does not do what Outcome says")
NIT = dict(F1, id="F4", severity="P2", summary="Naming")
INTENT = "Intent: yes, the diff still does what Outcome says."
WHY = "the spec rounds per line, see docs/rounding.md"


class OutcomeFlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_outcomes_"))
        self.board = self.dir / "board"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "app.py").write_text("v1\n", encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir)})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create("demo/core/T001", "Outcomes", self.board)["ref"]
        kb.api_ticket_edit(
            self.ref, board=self.board, outcome="Totals are correct for every cart.", scope="- src/app.py",
            plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
            prove="```bash\npytest\n```",
        )
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self._submit()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _checkpoint(self, **kw):
        return kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                                 files=["src/app.py"], board=self.board, **kw)

    def _submit(self, **kw):
        self._checkpoint(**kw)
        return kb.api_move(self.ref, "verify", "ready", self.board)

    def _reject(self, findings=(F1, F2, NIT), rulings=None, note="bugs"):
        qa = kb.api_qa_start(self.ref, self.board)
        return qa, kb.api_qa_reject(self.ref, qa["qa_nonce"], note, self.board, findings=list(findings), rulings=rulings)

    def _meta(self):
        return kb.parse_frontmatter(kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"))[0]

    def _hist(self):
        return kb_history.read_history(self.ref, self.board)

    # O1 + O2
    def test_gate_refuses_unanswered_then_accepts(self):
        self._reject()
        with self.assertRaises(ValueError) as cm:
            self._submit()
        self.assertIn("F1", str(cm.exception))
        self.assertIn("F2", str(cm.exception))
        self.assertNotIn("F4", str(cm.exception))  # P2 needs no answer
        self._checkpoint(finding_outcomes={"F1": {"outcome": "fixed"}})
        with self.assertRaises(ValueError) as cm:
            kb.api_move(self.ref, "verify", "ready", self.board)
        self.assertIn("F2", str(cm.exception))
        self._submit(finding_outcomes={"F2": {"outcome": "wont_fix", "note": "the real API is unreachable from CI, smoke run attached"}})
        self.assertEqual(self._meta()["status"], "verify")
        ev = [e for e in self._hist() if e.get("event") == qo.EVENT]
        self.assertEqual([sorted(e["outcomes"]) for e in ev], [["F1"], ["F2"]])
        self.assertIn("Worker answers", kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"))

    def test_pluto_outcome_validation(self):
        self._reject()
        bad = [
            {"F9": {"outcome": "fixed"}},                              # not an open finding
            {"F4": {"outcome": "fixed"}},                              # P2 is not blocking
            {"F1": {"outcome": "ignored"}},                            # unknown outcome
            {"F1": {"outcome": "disputed", "note": "no"}},             # dispute without a reason
            {"F1": {"outcome": "wont_fix"}},                           # wont_fix without a reason
            {},
            "F1=fixed",
        ]
        for raw in bad:
            with self.assertRaises(ValueError, msg=raw):
                self._checkpoint(finding_outcomes=raw)
        self.assertEqual([e for e in self._hist() if e.get("event") == qo.EVENT], [])

    def test_unstructured_legacy_rejection_has_no_gate(self):
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_qa_reject(self.ref, qa["qa_nonce"], "legacy free-text rejection", self.board)
        self._submit()
        self.assertEqual(self._meta()["status"], "verify")
        with self.assertRaises(ValueError):
            self._checkpoint(finding_outcomes={"F1": {"outcome": "fixed"}})  # nothing structured to answer

    # O4 rulings
    def test_disputes_shown_first_and_ruled(self):
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        qa = kb.api_qa_start(self.ref, self.board)
        wo = qa["worker_outcomes"]
        self.assertEqual([d["id"] for d in wo["disputed"]], ["F1"])
        self.assertEqual(wo["disputed"][0]["finding"]["summary"], "Wrong total")
        self.assertEqual(wo["answers"]["F2"]["outcome"], "fixed")
        keys = list(qa)
        self.assertLess(keys.index("worker_outcomes"), keys.index("body"))
        ev = self.dir / "qa.md"
        ev.write_text("Process & Checkpoint Audit A2\nDiff Review\nLiving Architecture\nPositive Tests\n"
                      "Negative Discriminator Tests\nPASS\n", encoding="utf-8")
        with self.assertRaises(ValueError):  # rulings missing
            kb.api_qa_approve(self.ref, qa["qa_nonce"], str(ev), "ok", self.board, findings=[])
        with self.assertRaises(ValueError):  # an upheld dispute is still blocking: approve is wrong
            kb.api_qa_approve(self.ref, qa["qa_nonce"], str(ev), "ok", self.board, findings=[],
                              rulings=[{"id": "F1", "ruling": "upheld", "note": "the cart total is still wrong"}])
        res = kb.api_qa_approve(self.ref, qa["qa_nonce"], str(ev), "ok", self.board, findings=[],
                                rulings=[{"id": "F1", "ruling": "withdrawn", "note": "per-line rounding is the spec"}])
        self.assertEqual(res["to"], "done")
        self.assertEqual(self._hist()[-1]["rulings"][0]["ruling"], "withdrawn")

    def test_pluto_rulings_validation_before_side_effects(self):
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        qa = kb.api_qa_start(self.ref, self.board)
        bad = [
            None,
            [{"id": "F2", "ruling": "upheld", "note": "not disputed at all"}],
            [{"id": "F1", "ruling": "maybe", "note": "unsure what to do"}],
            [{"id": "F1", "ruling": "upheld", "note": "no"}],
            [{"id": "F1", "ruling": "upheld", "note": "still wrong total"}, {"id": "F1", "ruling": "upheld", "note": "still wrong total"}],
        ]
        for rulings in bad:
            with self.assertRaises(ValueError, msg=rulings):
                kb.api_qa_reject(self.ref, qa["qa_nonce"], "still bad", self.board, findings=[F1], rulings=rulings)
        self.assertEqual(self._meta()["status"], "verify")  # nonce intact, nothing moved
        res = kb.api_qa_reject(self.ref, qa["qa_nonce"], "still bad", self.board, findings=[F1],
                               rulings=[{"id": "F1", "ruling": "upheld", "note": "cart of 2 still totals 1 item"}])
        self.assertEqual(res["to"], "build")

    def test_second_dispute_goes_to_arbiter(self):
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        self._reject(findings=[F1], rulings=[{"id": "F1", "ruling": "upheld", "note": "cart of 2 still totals 1 item"}])
        res = self._checkpoint(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY + " (again)"}})
        meta = self._meta()
        self.assertEqual((meta["status"], str(meta["arbiter_required"]).lower()), ("blocked", "true"))
        self.assertIn("F1", res.get("arbiter_required_reason", ""))
        st = kb.api_qa_start(self.ref, self.board, arbiter=True)
        self.assertEqual([f["id"] for f in st["arbiter_context"]["open_blocking"]], ["F1"])

    def test_upheld_intent_dispute_goes_to_arbiter(self):
        self._reject(findings=[F3])
        self._submit(finding_outcomes={"F3": {"outcome": "disputed", "note": "the Outcome asks for per-line totals only"}})
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError):  # parking for the arbiter needs an Intent line
            kb.api_qa_reject(self.ref, qa["qa_nonce"], "outcome mismatch", self.board, findings=[F3],
                             rulings=[{"id": "F3", "ruling": "upheld", "note": "Outcome says every cart"}])
        res = kb.api_qa_reject(self.ref, qa["qa_nonce"], f"outcome mismatch\n{INTENT}", self.board, findings=[F3],
                               rulings=[{"id": "F3", "ruling": "upheld", "note": "Outcome says every cart"}])
        self.assertEqual((res["to"], res.get("arbiter_required")), ("blocked", True))

    # C215 fixes
    def test_pluto_outcomes_only_in_build_and_refusal_writes_nothing(self):
        self._reject()
        kb.api_move(self.ref, "backlog", "parking it", self.board, agent_id="worker")
        n = len(self._hist())
        with self.assertRaises(ValueError):
            self._checkpoint(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}})
        self.assertEqual(len(self._hist()), n)
        self.assertEqual([e for e in self._hist() if e.get("event") == qo.EVENT], [])

    def test_redispute_in_final_fixes_round_unlocks_escalation(self):
        (self.board / "QA.md").write_text("---\nmax_rounds: 2\n---\n", encoding="utf-8")
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        _, rej = self._reject(findings=[F1], rulings=[{"id": "F1", "ruling": "upheld", "note": "cart of 2 still totals 1 item"}],
                              note=f"F1 stands\n{INTENT}")
        self.assertEqual(rej["to"], "blocked")  # round 2 = cap
        st = kb.api_qa_start(self.ref, self.board, arbiter=True)
        ev = self.dir / "arb.md"
        ev.write_text("## Arbiter Decision\nx\n## Findings Ruled\nF1 upheld\n## Prove Re-run\nn/a\n", encoding="utf-8")
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 stands; fix it in one last round.",
                            self.board, evidence_path=str(ev), final_fixes=["F1"])
        res = self._checkpoint(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY + " (third time)"}})
        self.assertIn("arbiter_required_reason", res)
        meta = self._meta()
        self.assertEqual((meta["status"], str(meta["final_fixes_failed"]).lower()), ("blocked", "true"))
        self.assertNotIn("final_fixes", meta)
        st = kb.api_qa_start(self.ref, self.board, arbiter=True)
        self.assertIn("escalate_human", st["arbiter_context"]["decisions"])  # no endless loop

    def test_reused_id_for_a_different_finding_is_not_a_second_dispute(self):
        (self.board / "QA.md").write_text("---\nmax_rounds: 5\n---\n", encoding="utf-8")
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        self._reject(findings=[F1], rulings=[{"id": "F1", "ruling": "upheld", "note": "cart of 2 still totals 1 item"}])
        self._submit(finding_outcomes={"F1": {"outcome": "fixed"}})
        other = dict(F1, file="src/tax.py", summary="Tax rounding off by one cent")
        self._reject(findings=[other])
        res = self._checkpoint(finding_outcomes={"F1": {"outcome": "disputed", "note": "tax rounding follows the law, see memo"}})
        self.assertNotIn("arbiter_required_reason", res)
        self.assertEqual(self._meta()["status"], "build")

    def test_metrics_count_one_answer_per_finding_per_round(self):
        self._reject()
        for outcome in ("fixed", "wont_fix", "fixed"):
            note = "" if outcome == "fixed" else "the real API is unreachable from CI, smoke run attached"
            self._checkpoint(finding_outcomes={"F1": {"outcome": outcome, "note": note}})
        fo = kb_qa_metrics.compute(self.board)["totals"]["finding_outcomes"]
        self.assertEqual((fo["answered"], fo["action_rate"]), (1, 1.0))

    # O3 metrics
    def test_metrics_action_dispute_withdrawn_rates(self):
        self._reject()
        self._submit(finding_outcomes={"F1": {"outcome": "disputed", "note": WHY}, "F2": {"outcome": "fixed"}})
        self._reject(findings=[F2], rulings=[{"id": "F1", "ruling": "withdrawn", "note": "per-line rounding is the spec"}])
        t = kb_qa_metrics.compute(self.board)["totals"]
        fo = t["finding_outcomes"]
        self.assertEqual((fo["answered"], fo["action_rate"], fo["dispute_rate"], fo["wont_fix_rate"]), (2, 0.5, 0.5, 0.0))
        self.assertEqual((fo["rulings"], fo["withdrawn_rate"]), (1, 1.0))
        self.assertEqual(fo["by_category"]["correctness"], {"disputed": 1, "withdrawn": 1})
        self.assertEqual(fo["by_category"]["test-fidelity"], {"fixed": 1})


class OutcomeUnitTests(unittest.TestCase):
    def test_previously_upheld_and_second_disputes(self):
        hist = [{"verdict": "reject", "actor": "kb-qa", "from": "verify", "to": "build", "findings": [F1],
                 "rulings": [{"id": "F1", "ruling": "upheld", "note": "x" * 12}]}]
        self.assertTrue(qo.previously_upheld(hist, "F1"))
        self.assertFalse(qo.previously_upheld(hist, "F2"))
        self.assertEqual(qo.second_disputes(hist, {"F1": {"outcome": "disputed"}, "F2": {"outcome": "disputed"}}), ["F1"])

    def test_upheld_intent_disputes(self):
        rulings = [{"id": "F3", "ruling": "upheld", "note": "x"}, {"id": "F1", "ruling": "upheld", "note": "x"},
                   {"id": "F5", "ruling": "withdrawn", "note": "x"}]
        self.assertEqual(qo.upheld_intent_disputes(rulings, {"F3": F3, "F1": F1, "F5": dict(F3, id="F5")}), ["F3"])


if __name__ == "__main__":
    unittest.main()
