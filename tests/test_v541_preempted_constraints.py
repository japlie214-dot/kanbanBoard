#!/usr/bin/env python3
"""Positive + Pluto Negative + Real Integration tests for KanbanBoard v5.4.1 (Zero-Case Pre-Empted Constraint Mining)."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_doc_constraints  # noqa: E402
import kb_doc_runner  # noqa: E402
import kb_doc_store  # noqa: E402
import kb_version  # noqa: E402


def _load_wire_module():
    spec = importlib.util.spec_from_file_location("wire_v541", ROOT / "scripts" / "wire_v541.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class TestV541PreemptedConstraints(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.board = self.base / "board"
        self.repo = self.base / "repo"
        (self.board / "demo" / "auth").mkdir(parents=True)
        (self.repo / "tests").mkdir(parents=True)
        (self.board / "demo" / "project.md").write_text(
            f"---\ntitle: Demo\nrepo_path: {self.repo}\n---\nDemo project.\n",
            encoding="utf-8",
        )
        (self.board / "demo" / "auth" / "epic.md").write_text(
            "---\nsummary: Hardened token signing\n---\nPrevent forged tokens.\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    # --- POSITIVE TESTS ---

    def test_clean_pass_mines_preempted_constraint_notes(self):
        (self.board / "demo" / "auth" / "T001-hmac.md").write_text(
            "---\ntitle: HMAC Gate\nstatus: done\n---\n"
            "## Prove\n"
            "- Constraint: Naive string equality leaks timing -> Used hmac.compare_digest.\n"
            "- Avoided: Unsigned JSON cookies allow role spoofing -> Signed payload with HMAC-SHA256.\n",
            encoding="utf-8",
        )
        ev = kb_doc_constraints.build_constraint_evidence(self.board, "demo", ["demo/auth/T001"])
        self.assertEqual(ev["evidence_tier"], "preempted")
        self.assertEqual(ev["cases"], [])
        self.assertEqual(len(ev["preempted_constraints"]), 2)
        self.assertIn("hmac.compare_digest", ev["preempted_constraints"][0]["text"])
        self.assertTrue(ev["has_recorded_constraints"])

    def test_clean_pass_mines_pluto_tests_from_ticket_and_confined_repo(self):
        (self.repo / "tests" / "test_auth_guard.py").write_text(
            'def test_happy_path():\n    """Accepts valid token."""\n    pass\n\n'
            'def test_pluto_rejects_tampered_signature():\n'
            '    """Tampered HMAC signature must fail verification."""\n    pass\n',
            encoding="utf-8",
        )
        (self.board / "demo" / "auth" / "T002-guard.md").write_text(
            "---\ntitle: Signature Guard\nstatus: done\n---\n"
            "## Prove\n"
            "- Ran `tests/test_auth_guard.py` (all green)\n"
            "- Pluto negative: rejects expired timestamp beyond 300s skew.\n",
            encoding="utf-8",
        )
        ev = kb_doc_constraints.build_constraint_evidence(self.board, "demo", ["demo/auth/T002"])
        self.assertEqual(ev["evidence_tier"], "pluto_tests")
        self.assertGreaterEqual(len(ev["pluto_tests"]), 2)
        names = [p["name"] for p in ev["pluto_tests"]]
        self.assertIn("test_pluto_rejects_tampered_signature", names)

    def test_tell_decisions_extracted_when_no_higher_tier_exists(self):
        tell_html = (
            "<h2>Overview</h2><p>Fast cache.</p>"
            "<h3>Why Built This Way</h3>"
            "<ul>"
            "<li>Naive in-memory dict grows unbounded -> Added LRU cap at 256 entries.</li>"
            "<li>Shared mutex stalled readers -> Switched to per-shard locks.</li>"
            "</ul>"
        )
        ev = kb_doc_constraints.build_constraint_evidence(
            self.board, "demo", [], tell_html=tell_html
        )
        self.assertEqual(ev["evidence_tier"], "tell_decisions")
        self.assertEqual(len(ev["tell_decisions"]), 2)
        self.assertIn("LRU cap", ev["tell_decisions"][0])

    def test_runner_tell_and_show_prompts_include_zero_case_tiers(self):
        (self.board / "demo" / "auth" / "T001.md").write_text(
            "---\ntitle: Cookie Lock\nstatus: done\n---\n"
            "## Prove\n"
            "- Constraint: Plain cookie allows role tampering -> Signed payload with HMAC.\n"
            "- Pluto negative: rejects expired session token cleanly.\n",
            encoding="utf-8",
        )
        kb_version.load_version_state(self.board, "demo")
        tell_prompt = kb_doc_runner.build_tell_prompt(self.board, "demo", "V1.0.0", ["demo/auth/T001"])
        self.assertIn("constraint_evidence", tell_prompt)
        self.assertIn("Signed payload with HMAC", tell_prompt)

        kb_doc_store.upsert_section(
            self.board, "demo", "auth",
            title="Auth",
            tell_html="<h3>Why Built This Way</h3><ul><li>Naive bearer lacks expiry -> Added 300s skew check.</li></ul>",
            version="V1.0.0",
            source_tickets=[],
        )
        show_prompt = kb_doc_runner.build_show_prompt(self.board, "demo", "auth")
        self.assertIn('"evidence_tier": "tell_decisions"', show_prompt)
        self.assertIn("300s skew check", show_prompt)

    def test_wire_v541_applies_and_is_idempotent(self):
        wire = _load_wire_module()
        self.assertEqual(wire.main(["--check"]), 0)
        mock = self.base / "mock_kb"
        (mock / "doc_prompts").mkdir(parents=True)
        (mock / "skills" / "kanban").mkdir(parents=True)
        (mock / "resources" / "app").mkdir(parents=True)
        (mock / ".claude-plugin").mkdir(parents=True)

        (mock / "kb_doc_runner.py").write_text(
            "import kb_doc_v401\nimport kb_doc_constraints\n\n"
            "def build_tell_prompt(board, project, slug):\n"
            "    bundle = kb_doc_v401.build_tell_context_v401(board, project, slug)\n"
            "    return bundle\n\n"
            "def build_show_prompt(board, project, slug):\n"
            "    bundle = kb_doc_v401.build_show_context_v401(board, project, slug)\n"
            '    bundle["constraint_evidence"] = kb_doc_constraints.build_constraint_evidence('
            'board, project, bundle.get("source_tickets") or [])\n'
            "    return bundle\n",
            encoding="utf-8",
        )
        (mock / "doc_prompts" / "TELL-GUIDE.md").write_text("# TELL Guide\nWrite clearly.\n", encoding="utf-8")
        (mock / "skills" / "kanban" / "SKILL.md").write_text("# Kanban Skill\nMove tickets.\n", encoding="utf-8")
        (mock / "viewer.py").write_text('server_version = "KanbanViewer/5.4.0"\n', encoding="utf-8")
        (mock / "mcp_server.py").write_text('SERVER_VERSION = "5.4.0"\n', encoding="utf-8")
        (mock / "resources" / "app" / "shell.js").write_text(
            '<span class="v42-hide-mini">v5.4.0</span>\n', encoding="utf-8"
        )
        (mock / "plugin.json").write_text(json.dumps({"name": "kb", "version": "5.4.0"}), encoding="utf-8")
        (mock / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": "kb", "version": "5.4.0"}), encoding="utf-8"
        )

        orig_root = wire.ROOT
        try:
            wire.ROOT = mock
            self.assertEqual(wire.main(["--check"]), 1)
            self.assertEqual(wire.main([]), 0)
            self.assertEqual(wire.main(["--check"]), 0)
            self.assertEqual(wire.main([]), 0)
            tell_txt = (mock / "doc_prompts" / "TELL-GUIDE.md").read_text(encoding="utf-8")
            skill_txt = (mock / "skills" / "kanban" / "SKILL.md").read_text(encoding="utf-8")
            runner_txt = (mock / "kb_doc_runner.py").read_text(encoding="utf-8")
            self.assertEqual(runner_txt.count('bundle["constraint_evidence"]'), 2)
            self.assertIn('tell_html=bundle.get("tell_html") or ""', runner_txt)
            self.assertEqual(tell_txt.count(wire.TELL_MARKER), 1)
            self.assertEqual(skill_txt.count(wire.SKILL_MARKER), 1)
            self.assertEqual(json.loads((mock / "plugin.json").read_text(encoding="utf-8"))["version"], "5.4.1")
        finally:
            wire.ROOT = orig_root

    # --- PLUTO NEGATIVE TESTS ---

    def test_pluto_blocks_path_traversal_outside_repo_root(self):
        secret = self.base / "test_secret_outside.py"
        secret.write_text(
            'def test_pluto_secret_leak():\n    """Must never be read via traversal."""\n    pass\n',
            encoding="utf-8",
        )
        (self.board / "demo" / "auth" / "T003-traversal.md").write_text(
            "---\ntitle: Traversal Probe\nstatus: done\n---\n"
            "## Prove\n"
            "- Referenced `../test_secret_outside.py` and `/etc/test_passwd.py`\n",
            encoding="utf-8",
        )
        ev = kb_doc_constraints.build_constraint_evidence(self.board, "demo", ["demo/auth/T003"])
        for p in ev["pluto_tests"]:
            self.assertNotIn("secret_leak", p["name"])
            self.assertNotIn("test_secret_outside", p["source"])

    def test_pluto_handles_missing_board_and_corrupt_inputs_without_crashing(self):
        missing_board = self.base / "does_not_exist"
        ev = kb_doc_constraints.build_constraint_evidence(
            missing_board, "ghost", ["../../etc/passwd", "bad/ref", ""]
        )
        self.assertEqual(ev["evidence_tier"], "inferred")
        self.assertFalse(ev["has_recorded_constraints"])
        self.assertEqual(ev["cases"], [])
        self.assertEqual(ev["preempted_constraints"], [])
        self.assertEqual(ev["pluto_tests"], [])

    def test_pluto_clips_oversized_constraint_payload(self):
        huge = "X" * 2000
        (self.board / "demo" / "auth" / "T004-huge.md").write_text(
            f"---\ntitle: Huge\nstatus: done\n---\n## Prove\n- Constraint: {huge}\n",
            encoding="utf-8",
        )
        ev = kb_doc_constraints.build_constraint_evidence(self.board, "demo", ["demo/auth/T004"])
        self.assertEqual(len(ev["preempted_constraints"]), 1)
        self.assertLessEqual(len(ev["preempted_constraints"][0]["text"]), 240)


if __name__ == "__main__":
    unittest.main()
