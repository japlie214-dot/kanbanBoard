#!/usr/bin/env python3
"""tests/test_v560_qa_findings.py - structured QA findings (v5.6 T001): positive + Pluto negative cases."""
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
import kb_history
import kb_qa_findings as qf
import kb_qa_metrics

def answer_open_findings(ref, board):
    """T004: a worker answers the last rejection's blocking findings before going back to verify."""
    import kb_history
    import kb_qa_outcomes
    open_ids = kb_qa_outcomes.missing_outcomes(kb_history.read_history(kb.full_ref(kb.resolve_ref(ref, board), board), board))
    status = kb.parse_frontmatter(kb.resolve_ref(ref, board).read_text(encoding="utf-8"))[0].get("status")
    if open_ids and status == "build":  # answers belong to the rework round
        kb.api_checkpoint(ref, board=board, finding_outcomes={i: {"outcome": "fixed"} for i in open_ids})


GOOD = {
    "id": "F1", "severity": "P1", "category": "correctness", "file": "src/app.py", "line": 12,
    "summary": "Off-by-one drops the last item",
    "failure_scenario": "items=[1,2,3] -> returns [1,2]",
}
NOTE = {
    "id": "F2", "severity": "P2", "category": "standards", "file": "src/app.py", "line": 0,
    "summary": "Name could be clearer", "failure_scenario": "readers confuse it with the old helper",
}


def evidence(extra: str = "") -> str:
    return (
        "# QA Evidence Report\nVerdict: PASS\n"
        "## Process & Checkpoint Audit\nVerified A1 and A2.\n"
        "## Diff Review\nMinimal.\n## Living Architecture\nOK\n"
        "## Positive Tests\nPASS\n## Negative Discriminator Tests\nPASS\n" + extra
    )


class ValidateFindingsTests(unittest.TestCase):
    def test_valid_finding_is_normalised(self):
        out = qf.validate_findings([{**GOOD, "severity": "p1", "category": "Correctness", "file": "src\\app.py"}])
        self.assertEqual(out[0]["severity"], "P1")
        self.assertEqual(out[0]["category"], "correctness")
        self.assertEqual(out[0]["file"], "src/app.py")
        self.assertFalse(out[0]["pre_existing"])

    def test_pluto_each_field_is_checked(self):
        cases = [
            ({"id": "X1"}, "findings[0].id"),
            ({"severity": "P3"}, "findings[0].severity"),
            ({"category": "style"}, "findings[0].category"),
            ({"file": ""}, "findings[0].file"),
            ({"line": -1}, "findings[0].line"),
            ({"line": True}, "findings[0].line"),
            ({"summary": "x" * 201}, "findings[0].summary"),
            ({"failure_scenario": "bad"}, "findings[0].failure_scenario"),
            ({"pre_existing": "yes"}, "findings[0].pre_existing"),
            ({"group": "Bad Group!"}, "findings[0].group"),
        ]
        for patch, field in cases:
            with self.assertRaises(ValueError) as cm:
                qf.validate_findings([{**GOOD, **patch}])
            self.assertIn(field, str(cm.exception), patch)
        with self.assertRaises(ValueError):
            qf.validate_findings([GOOD, dict(GOOD)])  # duplicate id
        with self.assertRaises(ValueError):
            qf.validate_findings({"id": "F1"})  # not a list

    def test_verdict_rules(self):
        block = qf.validate_findings([GOOD])
        notes = qf.validate_findings([NOTE])
        pre = qf.validate_findings([{**GOOD, "pre_existing": True}])
        qf.check_verdict("reject", block)
        qf.check_verdict("approve", notes)
        qf.check_verdict("approve", pre)
        with self.assertRaises(ValueError):
            qf.check_verdict("reject", notes)
        with self.assertRaises(ValueError):
            qf.check_verdict("reject", pre)
        with self.assertRaises(ValueError):
            qf.check_verdict("approve", block)

    def test_section_escapes_pipes(self):
        sec = qf.render_section(2, "reject", qf.validate_findings([{**GOOD, "summary": "a | b", "group": "off-by-one"}]))
        self.assertIn("## QA Findings (round 2: reject)", sec)
        self.assertIn("a \\| b", sec)
        self.assertIn("F1 (off-by-one)", sec)
        self.assertIn("src/app.py:12", sec)


class FindingsFlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_findings_"))
        self.board = self.dir / "board"
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir)})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create("demo/core/T001", "Findings flow", self.board)["ref"]
        kb.api_ticket_edit(
            self.ref, board=self.board, outcome="Observable outcome for the test.", scope="- src/app.py",
            plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
            prove="```bash\npytest\n```",
        )
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self._to_verify()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _to_verify(self):
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        answer_open_findings(self.ref, self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def _ticket(self):
        return kb.parse_frontmatter(Path(kb.resolve_ref(self.ref, self.board)).read_text(encoding="utf-8"))

    def _ev(self, text: str) -> str:
        p = self.dir / "qa.md"
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_reject_then_approve_records_rounds_and_findings(self):
        qa = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa["qa_round"], 1)
        self.assertIn("findings:", qa["findings_schema"])
        rej = kb.api_qa_reject(self.ref, qa["qa_nonce"], "Off-by-one", self.board, findings=[GOOD])
        self.assertEqual((rej["to"], rej["qa_round"], rej["findings_blocking"]), ("build", 1, 1))
        meta, body = self._ticket()
        self.assertEqual(str(meta["qa_round"]), "1")  # frontmatter values parse as strings
        self.assertIn("## QA Findings (round 1: reject)", body)
        self.assertIn("items=[1,2,3] -> returns [1,2]", body)

        self._to_verify()
        qa2 = kb.api_qa_start(self.ref, self.board)
        self.assertEqual(qa2["qa_round"], 2)
        app = kb.api_qa_approve(self.ref, qa2["qa_nonce"], self._ev(evidence("F2 noted as advisory.\n")),
                                "Fixed", self.board, findings=[NOTE])
        self.assertEqual((app["to"], app["qa_round"], app["findings_total"], app["findings_blocking"]), ("done", 2, 1, 0))
        _, body = self._ticket()
        self.assertIn("## QA Findings (round 2: approve)", body)

        hist = [e for e in kb_history.read_history(self.ref, self.board)
                if e.get("actor") == "kb-qa" and e.get("from") == "verify"]  # verdicts, not moves into verify
        self.assertEqual([(e["qa_round"], e["verdict"]) for e in hist], [(1, "reject"), (2, "approve")])
        self.assertEqual(hist[0]["findings"][0]["id"], "F1")
        totals = kb_qa_metrics.compute(self.board)["totals"]
        self.assertEqual(totals["reject_categories"], {"correctness": 1})

    def test_pluto_reject_with_only_p2_is_refused_and_nonce_survives(self):
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError):
            kb.api_qa_reject(self.ref, qa["qa_nonce"], "style only", self.board, findings=[NOTE])
        meta, _ = self._ticket()
        self.assertEqual(meta["status"], "verify")
        # nothing was burned: the same nonce still works for a valid verdict
        rej = kb.api_qa_reject(self.ref, qa["qa_nonce"], "real bug", self.board, findings=[GOOD])
        self.assertEqual(rej["to"], "build")

    def test_pluto_approve_with_blocking_finding_is_refused(self):
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError):
            kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(evidence("F1\n")), "x", self.board, findings=[GOOD])
        self.assertEqual(self._ticket()[0]["status"], "verify")

    def test_pluto_approve_evidence_must_list_finding_ids(self):
        qa = kb.api_qa_start(self.ref, self.board)
        with self.assertRaises(ValueError) as cm:
            kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(evidence()), "x", self.board, findings=[NOTE])
        self.assertIn("F2", str(cm.exception))

    def test_pre_existing_blocker_allowed_on_approve(self):
        qa = kb.api_qa_start(self.ref, self.board)
        pre = {**GOOD, "pre_existing": True}
        app = kb.api_qa_approve(self.ref, qa["qa_nonce"], self._ev(evidence("F1 pre-existing, out of scope.\n")),
                                "ok", self.board, findings=[pre])
        self.assertEqual(app["to"], "done")

    def test_worker_blocking_from_verify_is_not_a_qa_round(self):
        """kb-qa C192 F1: verify -> blocked without agent_id was logged as kb-qa and counted as a round."""
        kb.api_move(self.ref, "blocked", "waiting on a dependency", self.board)
        last = kb_history.read_history(self.ref, self.board)[-1]
        self.assertEqual((last["from"], last["to"]), ("verify", "blocked"))
        self.assertNotEqual(last["actor"], "kb-qa")
        answer_open_findings(self.ref, self.board)
        kb.api_move(self.ref, "verify", "unblocked", self.board)
        self.assertEqual(kb.api_qa_start(self.ref, self.board)["qa_round"], 1)
        self.assertEqual(kb_qa_metrics.compute(self.board)["totals"]["tickets_audited"], 0)

    def test_legacy_entries_recognised_by_marker_only(self):
        legacy = [
            {"actor": "kb-qa", "from": "verify", "to": "build", "note": "[QA REJECTED] bug"},
            {"actor": "kb-qa", "from": "verify", "to": "blocked", "note": "worker parked it"},
            {"actor": "kb-qa", "from": "verify", "to": "build", "note": "worker pulled back"},
            {"actor": "kb-qa", "from": "build", "to": "verify"},
            {"actor": "kb-qa", "from": "verify", "to": "done"},
        ]
        self.assertEqual([qf.is_qa_verdict(e) for e in legacy], ["reject", None, None, None, "approve"])
        self.assertEqual(qf.next_round(legacy), 3)

    def test_carriage_return_cannot_break_table_row(self):
        bad = {**GOOD, "summary": "a\rb", "failure_scenario": "x\r\n| injected | row"}
        sec = qf.render_section(1, "reject", qf.validate_findings([bad]))
        self.assertTrue(sec.splitlines()[-1].startswith("| F1"))
        self.assertNotIn("\r", sec)
        self.assertEqual(len(sec.strip().splitlines()), 4)  # heading, header, divider, one row

    def test_old_call_shape_still_works_with_deprecation(self):
        qa = kb.api_qa_start(self.ref, self.board)
        rej = kb.api_qa_reject(self.ref, qa["qa_nonce"], "free text reason", self.board)
        self.assertEqual(rej["to"], "build")
        self.assertIn("deprecated", rej["deprecation"])
        _, body = self._ticket()
        self.assertNotIn("## QA Findings", body)
        self.assertEqual(kb_qa_metrics.compute(self.board)["totals"]["reject_categories"], {"unstructured": 1})

    def test_mcp_passes_findings_and_reports_round(self):
        import mcp_server
        qa = kb.api_qa_start(self.ref, self.board)
        sent = []
        with mock.patch.object(mcp_server, "send_tool_result",
                               side_effect=lambda req_id, text, is_error=False, extra_result=None: sent.append((text, is_error))), \
                mock.patch.object(mcp_server.kb_qa_otp, "verify_passkey", return_value=(True, "")):
            mcp_server.handle_tool_call(1, "kanban_qa", {
                "action": "reject", "ref": self.ref, "qa_nonce": qa["qa_nonce"], "note": "bug",
                "findings": [GOOD], "qa_passkey": "x"}, self.board, mode="qa")
        self.assertTrue(sent, "no MCP result")
        text, is_error = sent[-1]
        self.assertFalse(is_error, text)
        self.assertIn("QA round: 1/3 | findings: 1 (1 blocking)", text)


if __name__ == "__main__":
    unittest.main()
