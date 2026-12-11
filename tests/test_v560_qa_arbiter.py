#!/usr/bin/env python3
"""tests/test_v560_qa_arbiter.py - kb-qa-arbiter (v5.6 T009): positive + Pluto negative cases."""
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
for p in (ROOT, ROOT / "hooks"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import guard
import kb
import kb_history
import kb_qa_metrics
import kb_qa_otp
import kb_qa_rules

def answer_open_findings(ref, board):
    """T004: a worker answers the last rejection's blocking findings before going back to verify."""
    import kb_history
    import kb_qa_outcomes
    open_ids = kb_qa_outcomes.missing_outcomes(kb_history.read_history(kb.full_ref(kb.resolve_ref(ref, board), board), board))
    status = kb.parse_frontmatter(kb.resolve_ref(ref, board).read_text(encoding="utf-8"))[0].get("status")
    if open_ids and status == "build":  # answers belong to the rework round
        kb.api_checkpoint(ref, board=board, finding_outcomes={i: {"outcome": "fixed"} for i in open_ids})


F1 = {"id": "F1", "severity": "P1", "category": "correctness", "file": "src/app.py", "line": 3,
      "summary": "Wrong total", "failure_scenario": "cart of 2 items -> total of 1 item"}
F9 = dict(F1, id="F9", summary="Unrelated nit raised late", file="src/util.py")
REG = dict(F1, id="F10", category="regression", summary="Fix broke rounding")
INTENT = "Intent: yes, the diff still does what Outcome says."
QA_KEY, ARB_KEY = "Qa1234Kb", "Arb98765"


class ArbiterFlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_arbiter_"))
        self.board = self.dir / "board"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "app.py").write_text("v1\n", encoding="utf-8")
        # Temp workspace, and never the real QA signing secret (QA.md house rule; C207 F4).
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir), "KANBAN_QA_SECRET": "",
                                                "KANBAN_QA_SECRET_FILE": str(self.dir / "no-secret")})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        # Round cap 1, so the first rejection parks the ticket for the arbiter.
        kb_qa_rules.qa_path(self.board).write_text("---\nmax_rounds: 1\n---\n# House rules\n- keep it simple\n", encoding="utf-8")
        self.sha = kb_qa_rules.read(self.board)["sha256"][:12]
        self.ref = kb.api_create("demo/core/T001", "Arbiter flow", self.board)["ref"]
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

    # helpers
    def _submit(self):
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        answer_open_findings(self.ref, self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def _park(self, findings=(F1,)):
        qa = kb.api_qa_start(self.ref, self.board)
        return kb.api_qa_reject(self.ref, qa["qa_nonce"], f"bug\n{INTENT}", self.board, findings=list(findings))

    def _meta(self):
        return kb.parse_frontmatter(kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"))[0]

    def _body(self):
        return kb.parse_frontmatter(kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"))[1]

    def _ev(self, *cite, sections=("Arbiter Decision", "Findings Ruled", "Prove Re-run"), prove=None):
        """Arbiter report: finding ids are ruled; an acceptance id (A*) gets a verdict line."""
        body = {"Arbiter Decision": "decided after reading the history",
                "Findings Ruled": "\n".join(f"- {c}: ruled" for c in cite if not c.startswith("A")),
                "Prove Re-run": prove if prove is not None else "$ pytest -q\n3 passed in 0.21s (all green, no failures)"}
        text = "\n".join(f"## {s}\n{body[s]}" for s in sections)
        text += "\n## Acceptance Checks\n" + "\n".join(f"{c}: PASS - re-ran pytest -q, 3 passed" for c in cite if c.startswith("A"))
        self._n = getattr(self, "_n", 0) + 1
        p = self.dir / f"arbiter-{self._n}.md"  # one file per call: callers build several reports up front
        p.write_text(text + f"\nQA.md sha256:{self.sha}\n", encoding="utf-8")
        return str(p)

    def _arb_start(self):
        return kb.api_qa_start(self.ref, self.board, arbiter=True)

    # trigger + start
    def test_cap_parks_for_arbiter_and_start_rules(self):
        res = self._park()
        self.assertEqual((res["to"], res["arbiter_required"]), ("blocked", True))
        with self.assertRaises(ValueError):
            kb.api_qa_start(self.ref, self.board)  # kb-qa cannot pick up a parked ticket
        st = self._arb_start()
        ctx = st["arbiter_context"]
        self.assertEqual([f["id"] for f in ctx["open_blocking"]], ["F1"])
        self.assertEqual(ctx["decisions"], ["approve", "final_fixes", "rescope"])  # no escalate_human yet
        self.assertNotIn("findings_schema", st)
        self.assertIn("qa_rules", st)

    def test_pluto_arbiter_start_needs_parked_ticket(self):
        with self.assertRaises(ValueError):
            self._arb_start()  # ticket is in verify, not parked
        kb.mark_arbiter_required(self.ref, "finding F1 disputed twice", self.board)
        self.assertEqual(self._meta()["status"], "blocked")
        self.assertIn("arbiter_context", self._arb_start())
        with self.assertRaises(ValueError):
            kb.mark_arbiter_required(self.ref, "short", self.board)

    # approve
    def test_approve_withdraws_and_certifies(self):
        self._park()
        st = self._arb_start()
        res = kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "approve", "F1 misreads the spec; totals are right.",
                                  self.board, evidence_path=self._ev("F1", "A2"),
                                  withdrawn=[{"id": "F1", "reason": "the spec rounds per line, the code is right"}])
        self.assertEqual(res["to"], "done")
        meta = self._meta()
        for k in ("arbiter_required", "final_fixes", "final_fixes_failed"):
            self.assertNotIn(k, meta)
        self.assertRegex(self._body(), r"- \[ \] A2 ")  # C207 F3: the arbiter never ticks boxes itself
        last = kb_history.read_history(self.ref, self.board)[-1]
        self.assertEqual(last["acceptance_verified"], ["A2"])
        self.assertEqual((last["actor"], last["arbiter_decision"], last["from"], last["to"]),
                         ("kb-qa-arbiter", "approve", "blocked", "done"))
        self.assertNotIn("verdict", last)  # not counted as a kb-qa round

    def test_pluto_approve_refusals_change_nothing(self):
        self._park()
        st = self._arb_start()
        n = st["qa_nonce"]
        w = [{"id": "F1", "reason": "the spec rounds per line, the code is right"}]
        bad = [
            dict(decision="approve", summary="F1 stands but approve anyway please", evidence_path=self._ev("F1", "A2")),
            dict(decision="approve", summary="too short", evidence_path=self._ev("F1", "A2"), withdrawn=w),
            dict(decision="approve", summary="F1 misreads the spec; totals are right.", evidence_path=self._ev("F1"), withdrawn=w),
            dict(decision="approve", summary="F1 misreads the spec; totals are right.",
                 evidence_path=self._ev("F1", "A2", sections=("Arbiter Decision",)), withdrawn=w),
            dict(decision="approve", summary="F1 misreads the spec; totals are right.", evidence_path=self._ev("F1", "A2"),
                 withdrawn=[{"id": "F1", "reason": "nope"}]),
            dict(decision="approve", summary="F1 misreads the spec; totals are right.", evidence_path=self._ev("F1", "A2", "F7"),
                 withdrawn=w + [{"id": "F7", "reason": "never reported by kb-qa at all"}]),
            dict(decision="ship_it", summary="F1 misreads the spec; totals are right.", evidence_path=self._ev("F1", "A2"), withdrawn=w),
            dict(decision="escalate_human", summary="cannot decide this one, need a person", evidence_path=self._ev("F1")),
            dict(decision="approve", summary="F1 misreads the spec; totals are right.",
                 evidence_path=self._ev("F1", "A2", prove="ok"), withdrawn=w),  # Prove Re-run without output
        ]
        for kw in bad:
            with self.assertRaises((ValueError, PermissionError), msg=kw):
                kb.api_qa_arbitrate(self.ref, n, board=self.board, **kw)
        with self.assertRaises(PermissionError):
            kb.api_qa_arbitrate(self.ref, "wrong-nonce", "approve", "F1 misreads the spec; totals are right.",
                                self.board, evidence_path=self._ev("F1", "A2"), withdrawn=w)
        self.assertEqual((self._meta()["status"], str(self._meta()["arbiter_required"]).lower()), ("blocked", "true"))
        # The nonce survived every refusal.
        res = kb.api_qa_arbitrate(self.ref, n, "approve", "F1 misreads the spec; totals are right.", self.board,
                                  evidence_path=self._ev("F1", "A2"), withdrawn=w)
        self.assertEqual(res["to"], "done")

    # final_fixes -> escalation
    def test_final_fixes_limits_next_audit_then_escalation(self):
        self._park()
        st = self._arb_start()
        res = kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 is real; fix only F1 in one round.",
                                  self.board, evidence_path=self._ev("F1"), final_fixes=["F1"])
        self.assertEqual(res["to"], "build")
        meta = self._meta()
        self.assertEqual(meta["final_fixes"], "F1")
        self.assertFalse(meta.get("owner"))  # cleared, so the worker can claim it again
        self.assertNotIn("arbiter_required", meta)

        self._submit()
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa["final_fixes"]["ids"], ["F1"])
        self.assertEqual(qa["final_fixes"]["findings"][0]["summary"], "Wrong total")
        with self.assertRaises(ValueError):  # F9 is outside the closed list and not a regression
            kb.api_qa_reject(self.ref, qa["qa_nonce"], f"new nit\n{INTENT}", self.board, findings=[F9])
        with self.assertRaises(ValueError):  # unstructured rejection not allowed in a final_fixes audit
            kb.api_qa_reject(self.ref, qa["qa_nonce"], f"still broken\n{INTENT}", self.board)
        rej = kb.api_qa_reject(self.ref, qa["qa_nonce"], f"F1 still wrong, F10 regression\n{INTENT}", self.board,
                               findings=[F1, REG])
        self.assertEqual(rej["to"], "blocked")
        meta = self._meta()
        self.assertEqual(str(meta["final_fixes_failed"]).lower(), "true")
        self.assertNotIn("final_fixes", meta)

        st = self._arb_start()
        self.assertIn("escalate_human", st["arbiter_context"]["decisions"])
        with self.assertRaises(ValueError):  # no second final_fixes round
            kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "one more round on F1 and F10 please",
                                self.board, evidence_path=self._ev("F1", "F10"), final_fixes=["F1"])
        esc = kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "escalate_human",
                                  "Spec is ambiguous on rounding; a person must pick per-line or per-cart.",
                                  self.board, evidence_path=self._ev("F1", "F10"))
        self.assertTrue(esc["human_required"])
        meta = self._meta()
        self.assertEqual((meta["status"], str(meta["human_required"]).lower()), ("blocked", "true"))
        self.assertNotIn("arbiter_required", meta)
        self.assertEqual(kb_history.read_history(self.ref, self.board)[-1]["arbiter_decision"], "escalate_human")

    def test_final_fixes_then_kb_qa_approve_clears_state(self):
        self._park()
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 is real; fix only F1 in one round.",
                            self.board, evidence_path=self._ev("F1"), final_fixes=["F1"])
        self._submit()
        qa = kb.api_qa_start(self.ref, self.board)
        ev = self.dir / "qa.md"
        ev.write_text("Process & Checkpoint Audit A2\nDiff Review\nLiving Architecture\nPositive Tests\n"
                      f"Negative Discriminator Tests\nPASS\nQA.md sha256:{self.sha}\n", encoding="utf-8")
        res = kb.api_qa_approve(self.ref, qa["qa_nonce"], str(ev), "F1 fixed", self.board, findings=[])
        self.assertEqual(res["to"], "done")
        self.assertNotIn("final_fixes", self._meta())

    def test_pluto_final_fixes_ids_must_be_reported(self):
        self._park()
        st = self._arb_start()
        for ids in ([], ["F1", "F1"], ["F42"]):
            with self.assertRaises(ValueError, msg=ids):
                kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "fix these findings in one round",
                                    self.board, evidence_path=self._ev("F1", "F42"), final_fixes=ids)

    # rescope
    def test_rescope_creates_followups_trims_and_approves(self):
        self._park()
        st = self._arb_start()
        res = kb.api_qa_arbitrate(
            self.ref, st["qa_nonce"], "rescope", "Per-cart rounding is new scope; ship per-line now.", self.board,
            evidence_path=self._ev("F1", "A2"), trimmed_outcome="Totals are correct with per-line rounding.",
            followups=[{"title": "Per-cart rounding mode", "outcome": "Carts can round once at the total.", "findings": ["F1"]}],
        )
        self.assertEqual(res["to"], "done")
        self.assertEqual(len(res["followups"]), 1)
        new = kb.resolve_ref(res["followups"][0], self.board)
        self.assertIn("Carts can round once at the total.", new.read_text(encoding="utf-8"))
        self.assertIn("Totals are correct with per-line rounding.", self._body())
        self.assertNotIn("Totals are correct for every cart.", self._body())

    def test_pluto_rescope_needs_followups_and_outcome(self):
        self._park()
        st = self._arb_start()
        base = dict(decision="rescope", summary="Per-cart rounding is new scope; ship per-line now.",
                    evidence_path=self._ev("F1", "A2"))
        bad = [
            dict(base, trimmed_outcome="short", followups=[{"title": "Per-cart rounding mode", "outcome": "Carts round at total.", "findings": ["F1"]}]),
            dict(base, trimmed_outcome="Totals are correct with per-line rounding.", followups=[]),
            dict(base, trimmed_outcome="Totals are correct with per-line rounding.",
                 followups=[{"title": "Per-cart rounding mode", "outcome": "Carts round at total."}]),  # F1 neither moved nor withdrawn
        ]
        for kw in bad:
            with self.assertRaises(ValueError, msg=kw):
                kb.api_qa_arbitrate(self.ref, st["qa_nonce"], board=self.board, **kw)
        self.assertEqual(len(list((self.board / "demo" / "core").glob("T*.md"))), 1)  # no follow-up created

    # C207 F1: no way around the arbiter
    def test_pluto_worker_cannot_unpark(self):
        self._park()
        for target in ("build", "verify", "backlog"):
            with self.assertRaises(PermissionError, msg=target):
                kb.api_move(self.ref, target, "retry without the arbiter", self.board, agent_id="worker")
        self.assertEqual(self._meta()["status"], "blocked")

    def test_human_required_needs_force_and_reason(self):
        self._park()
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 is real; fix only F1 in one round.",
                            self.board, evidence_path=self._ev("F1"), final_fixes=["F1"])
        self._submit()
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_qa_reject(self.ref, qa["qa_nonce"], f"F1 still wrong\n{INTENT}", self.board, findings=[F1])
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "escalate_human", "Spec is ambiguous; a person must pick a rounding rule.",
                            self.board, evidence_path=self._ev("F1"))
        with self.assertRaises(PermissionError):
            kb.api_move(self.ref, "build", "trying again", self.board, agent_id="worker")
        with self.assertRaises(PermissionError):  # C209 F6: force + a reason is not a person's decision
            kb.api_move(self.ref, "build", "decided: per-line rounding", self.board, agent_id="worker",
                        force=True, reason="Product owner chose per-line rounding")
        self.assertEqual(self._meta()["status"], "blocked")
        for bad in (("ship", "Product owner chose per-line"), ("build", "short")):
            with self.assertRaises(ValueError):
                kb.api_human_decide(self.ref, bad[0], "Pat", bad[1], self.board)
        res = kb.api_human_decide(self.ref, "approve", "Pat", "Product owner chose per-line rounding", self.board)
        self.assertEqual(res["to"], "done")
        meta = self._meta()
        self.assertNotIn("human_required", meta)
        self.assertEqual((str(meta["manual_approval"]).lower(), meta["approved_by"]), ("true", "Pat"))
        last = kb_history.read_history(self.ref, self.board)[-1]
        self.assertEqual((last["actor"], last["human_decision"]), ("human:Pat", "approve"))
        with self.assertRaises(ValueError):  # only escalated tickets are decided here
            kb.api_human_decide(self.ref, "build", "Pat", "Product owner chose per-line rounding", self.board)

    def test_viewer_human_decide_endpoint(self):
        import json as _json
        import threading
        import urllib.request
        import viewer
        self._park()
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "final_fixes", "F1 is real; fix only F1 in one round.",
                            self.board, evidence_path=self._ev("F1"), final_fixes=["F1"])
        self._submit()
        qa = kb.api_qa_start(self.ref, self.board)
        kb.api_qa_reject(self.ref, qa["qa_nonce"], f"F1 still wrong\n{INTENT}", self.board, findings=[F1])
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "escalate_human", "Spec is ambiguous; a person must pick a rounding rule.",
                            self.board, evidence_path=self._ev("F1"))
        httpd = viewer.KanbanServer(self.board, 0)
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        port = httpd.server_address[1]
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/board?summary=1") as r:
                rows = _json.loads(r.read().decode("utf-8"))
            self.assertIn('"human_required": true', _json.dumps(rows))

            def post(csrf, payload):
                req = urllib.request.Request(f"http://127.0.0.1:{port}/api/ticket/human-decide", method="POST",
                                             data=_json.dumps(payload).encode("utf-8"),
                                             headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}",
                                                      "X-Kanban-CSRF": csrf})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, _json.loads(r.read().decode("utf-8"))
                except urllib.error.HTTPError as e:
                    return e.code, _json.loads(e.read().decode("utf-8"))

            payload = {"ref": self.ref, "decision": "build", "approver": "Pat", "reason": "Product owner chose per-line rounding"}
            self.assertEqual(post("wrong-token", payload)[0], 403)
            with mock.patch.dict(os.environ, {"KANBAN_TEST_AUTO_CONFIRM": "1"}):
                code, body = post(httpd.csrf_token, payload)
            self.assertEqual(code, 200, body)
            self.assertEqual(self._meta()["status"], "build")
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_pluto_retire_and_rehome_refused_while_parked(self):
        """C210 F9: retire dropped a parked ticket to backlog with its flags, so no one decided it."""
        import kb_crud
        self._park()
        path = kb.resolve_ref(self.ref, self.board)
        before = path.read_text(encoding="utf-8")
        with self.assertRaises(PermissionError):
            kb_crud.api_retire(self.ref, "no longer needed", self.board)
        with self.assertRaises(PermissionError):
            kb_crud.api_rehome(self.ref, "other", self.board)
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        meta = self._meta()
        meta.pop("arbiter_required")
        meta["human_required"] = True
        with kb.board_lock(self.board):
            kb.kb_fs.atomic_write_text(path, kb.render_frontmatter(meta, self._body()))
        with self.assertRaises(PermissionError):
            kb_crud.api_retire(self.ref, "no longer needed", self.board)

    def test_pluto_negated_acceptance_verdicts_refused(self):
        self._park()
        st = self._arb_start()
        w = [{"id": "F1", "reason": "the spec rounds per line, the code is right"}]
        for line in ("A2: NOT PASS - tests fail", "A2: FAIL", "A2: PASS? no, it FAILED", "Re A2 we did not PASS it",
                     "A2: PASSED... NOT", "A20: PASS - wrong id"):
            p = self.dir / "neg.md"
            p.write_text(f"## Arbiter Decision\nx\n## Findings Ruled\nF1 withdrawn\n## Prove Re-run\n$ pytest -q\n3 passed in 0.21s (all green, no failures)\n"
                         f"## Acceptance Checks\n{line}\nQA.md sha256:{self.sha}\n", encoding="utf-8")
            with self.assertRaises(ValueError, msg=line):
                kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "approve", "F1 misreads the spec; totals are right.",
                                    self.board, evidence_path=str(p), withdrawn=w)
        self.assertEqual(self._meta()["status"], "blocked")

    # C207 F2: a refused move leaves nothing behind
    def test_pluto_refused_move_leaves_no_followups_or_trim(self):
        self._park()
        st = self._arb_start()
        before = kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8")
        args = dict(evidence_path=self._ev("F1", "A2"), trimmed_outcome="Totals are correct with per-line rounding.",
                    followups=[{"title": "Per-cart rounding mode", "outcome": "Carts can round once at the total.", "findings": ["F1"]}])
        with mock.patch.object(kb, "api_move", side_effect=ValueError("QA.md changed since kanban_qa start")):
            with self.assertRaises(ValueError):
                kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "rescope", "Per-cart rounding is new scope; ship per-line now.",
                                    self.board, **args)
        self.assertEqual(kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"), before)
        self.assertEqual(len(list((self.board / "demo" / "core").glob("T*.md"))), 1)
        res = kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "rescope", "Per-cart rounding is new scope; ship per-line now.",
                                  self.board, **args)  # same nonce still works
        self.assertEqual(len(res["followups"]), 1)

    # metrics
    def test_metrics_count_arbiter_decisions(self):
        self._park()
        st = self._arb_start()
        kb.api_qa_arbitrate(self.ref, st["qa_nonce"], "approve", "F1 misreads the spec; totals are right.", self.board,
                            evidence_path=self._ev("F1", "A2"),
                            withdrawn=[{"id": "F1", "reason": "the spec rounds per line, the code is right"}])
        t = kb_qa_metrics.compute(self.board)["totals"]
        self.assertEqual((t["arbiter_rate"], t["arbiter_decisions"], t["passed_by_arbiter"], t["human_escalation_rate"]),
                         (1.0, {"approve": 1}, 1, 0.0))
        self.assertEqual(t["rejections"], 1)


class ArbiterRoleTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_arbiter_roles_"))
        (self.dir / "qa").write_text(QA_KEY + "\n", encoding="utf-8")
        (self.dir / "arb").write_text(ARB_KEY + "\n", encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"KANBAN_QA_PASSKEY_FILE": str(self.dir / "qa"),
                                                "KANBAN_QA_ARBITER_PASSKEY_FILE": str(self.dir / "arb")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_passkey_role(self):
        self.assertEqual(kb_qa_otp.passkey_role(QA_KEY)[0], "qa")
        self.assertEqual(kb_qa_otp.passkey_role(ARB_KEY)[0], "arbiter")
        for bad in ("", "Zzzzzzzz", QA_KEY.lower()):
            self.assertIsNone(kb_qa_otp.passkey_role(bad)[0])

    def test_mcp_refuses_cross_role_actions(self):
        import mcp_server
        sent = []
        with mock.patch.object(mcp_server, "send_tool_result",
                               side_effect=lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))):
            mcp_server.handle_tool_call(1, "kanban_qa", {"action": "arbitrate", "ref": "demo/core/T001", "qa_passkey": QA_KEY,
                                                         "qa_nonce": "x", "decision": "approve"}, self.dir, mode="qa")
            mcp_server.handle_tool_call(2, "kanban_qa", {"action": "approve", "ref": "demo/core/T001", "qa_passkey": ARB_KEY,
                                                         "qa_nonce": "x", "evidence_path": "e.md", "note": "n"}, self.dir, mode="qa")
            mcp_server.handle_tool_call(3, "kanban_qa", {"action": "reject", "ref": "demo/core/T001", "qa_passkey": ARB_KEY,
                                                         "qa_nonce": "x", "note": "n"}, self.dir, mode="qa")
            mcp_server.handle_tool_call(4, "kanban_qa", {"action": "arbitrate", "ref": "demo/core/T001", "qa_passkey": ARB_KEY,
                                                         "qa_nonce": "x", "decision": "approve",
                                                         "summary": f"leaks the key {ARB_KEY} here"}, self.dir, mode="qa")
        self.assertTrue(all(err for _, err in sent))
        self.assertIn("belongs to kb-qa-arbiter", sent[0][0])
        self.assertIn("belongs to kb-qa", sent[1][0])
        self.assertIn("belongs to kb-qa", sent[2][0])
        self.assertIn("never be echoed in summary", sent[3][0])

    def test_sync_renders_arbiter_with_its_own_key(self):
        agents = self.dir / "agents"
        agents.mkdir()
        with mock.patch.dict(os.environ, {"KANBAN_QA_AGENT_TARGETS": str(agents / "kb-qa.md"),
                                          "KANBAN_QA_ARBITER_AGENT": str(agents / "kb-qa-arbiter.md")}), \
                mock.patch.object(kb_qa_otp, "claude_user_agent", return_value=agents / "kb-qa.md"):
            (self.dir / "arb").unlink()
            self.assertEqual(kb_qa_otp.main(["--sync"]), 0)
        arb_text = (agents / "kb-qa-arbiter.md").read_text(encoding="utf-8")
        qa_text = (agents / "kb-qa.md").read_text(encoding="utf-8")
        arb_key = (self.dir / "arb").read_text(encoding="utf-8").strip()
        self.assertIn(f"QA_PASSKEY: {arb_key}", arb_text)
        self.assertIn("name: kb-qa-arbiter", arb_text)
        self.assertIn("model: claude-opus-5-5", arb_text)
        self.assertIn(f"QA_PASSKEY: {QA_KEY}", qa_text)
        self.assertNotEqual(arb_key, QA_KEY)
        self.assertEqual(kb_qa_otp.passkey_role(arb_key)[0], "arbiter")


class ArbiterGuardTests(unittest.TestCase):
    def test_arbiter_may_call_kanban_qa_others_may_not(self):
        tool = "mcp__plugin_kanban-board_kanban__kanban_qa"
        self.assertTrue(guard.evaluate_claude({"tool_name": tool, "agent_type": "kb-qa-arbiter", "tool_input": {}})[0])
        for who in ("", "general-purpose", "kb-qa-arbiter-x", "kanban-board:kb-qa-arbiter"):
            self.assertFalse(guard.evaluate_claude({"tool_name": tool, "agent_type": who, "tool_input": {}})[0], who)

    def test_arbiter_files_protected_like_kb_qa(self):
        home = os.path.expanduser("~").replace("\\", "/")
        for tool, inp in (
            ("Read", {"file_path": f"{home}/.claude/agents/kb-qa-arbiter.md"}),
            ("Read", {"file_path": f"{home}/.kanban/.qa_passkey_arbiter"}),
            ("Write", {"file_path": "C:/Projects/kanbanBoard/templates/kb-qa-arbiter.md"}),
            ("Edit", {"file_path": f"{home}/.claude/agents/kb-qa-arbiter.md"}),
            ("Bash", {"command": "cat ~/.claude/agents/kb-qa-arbiter.md"}),
            ("PowerShell", {"command": "Get-Content $HOME/.kanban/.qa_passkey_arbiter"}),
            ("Bash", {"command": "cat ~/.claude/agents/kb-qa-a*.md"}),
            ("Bash", {"command": "echo x > templates/kb-qa-arbiter.md"}),
        ):
            ok, _ = guard.evaluate_claude({"tool_name": tool, "tool_input": inp, "cwd": "C:/Projects/kanbanBoard"})
            self.assertFalse(ok, f"{tool} {inp}")
        # Reading the template (placeholder only) stays allowed, as for kb-qa.md.
        self.assertTrue(guard.evaluate_claude({"tool_name": "Bash", "tool_input": {"command": "git diff -- templates/kb-qa-arbiter.md"},
                                               "cwd": "C:/Projects/kanbanBoard"})[0])

    def test_template_has_placeholder_only(self):
        text = (ROOT / "templates" / "kb-qa-arbiter.md").read_text(encoding="utf-8")
        self.assertIn("QA_PASSKEY: __QA_PASSKEY__", text)
        self.assertIn("name: kb-qa-arbiter", text)


if __name__ == "__main__":
    unittest.main()
