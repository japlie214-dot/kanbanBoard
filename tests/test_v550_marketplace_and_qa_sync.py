"""v5.5.x: marketplace manifest, template-rendered user-level kb-qa, guard hardening, Edit-only deny rules."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "hooks"))
sys.path.insert(0, str(ROOT / "scripts"))

import guard  # noqa: E402
import install_qa_lock  # noqa: E402
import kb_qa_otp  # noqa: E402

TEMPLATE = "---\nname: kb-qa\n---\n# QA\nQA_PASSKEY: __QA_PASSKEY__\n"


class UserAgentFromTemplateTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.home = Path(self.td.name)
        self.template = self.home / "plugin" / "templates" / "kb-qa.md"
        self.template.parent.mkdir(parents=True)
        self.template.write_text(TEMPLATE, encoding="utf-8")
        self.user_agent = self.home / ".claude" / "agents" / "kb-qa.md"
        self.key_path = self.home / ".kanban" / "key"
        self.env = mock.patch.dict(os.environ, {"KANBAN_QA_PASSKEY_FILE": str(self.key_path)})
        self.env.start()
        self.home_patch = mock.patch.object(Path, "home", return_value=self.home)
        self.home_patch.start()
        self.tpl_patch = mock.patch.object(kb_qa_otp, "AGENT_TEMPLATE", self.template)
        self.tpl_patch.start()

    def tearDown(self):
        self.tpl_patch.stop()
        self.home_patch.stop()
        self.env.stop()
        self.td.cleanup()

    def _key(self):
        return self.key_path.read_text(encoding="utf-8").strip()

    def test_sync_creates_user_agent_from_template_with_real_key(self):
        self.assertFalse(self.user_agent.exists())
        self.assertEqual(kb_qa_otp.main(["--sync"]), 0)
        text = self.user_agent.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: kb-qa\n"))
        self.assertNotIn("__QA_PASSKEY__", text)
        self.assertIn(f"QA_PASSKEY: {self._key()}", text)
        self.assertTrue(kb_qa_otp.verify_passkey(self._key())[0])

    def test_sync_carries_template_updates_and_keeps_key(self):
        kb_qa_otp.main(["--sync"])
        key = self._key()
        self.template.write_text(TEMPLATE.replace("# QA", "# QA v2"), encoding="utf-8")
        kb_qa_otp.main(["--sync"])
        text = self.user_agent.read_text(encoding="utf-8")
        self.assertIn("# QA v2", text)
        self.assertIn(f"QA_PASSKEY: {key}", text)
        self.assertEqual(self._key(), key)

    def test_rotation_reaches_user_agent(self):
        kb_qa_otp.main(["--sync"])
        old = self._key()
        new, _ = kb_qa_otp.rotate_passkey()
        self.assertNotEqual(old, new)
        self.assertIn(f"QA_PASSKEY: {new}", self.user_agent.read_text(encoding="utf-8"))
        self.assertFalse(kb_qa_otp.verify_passkey(old)[0])

    def test_missing_template_creates_nothing_and_says_so(self):
        import io
        self.template.unlink()
        err = io.StringIO()
        with mock.patch.object(sys, "stderr", err):
            self.assertEqual(kb_qa_otp.main(["--sync"]), 0)
        self.assertFalse(self.user_agent.exists())
        self.assertIn("template missing", err.getvalue())

    def test_plugin_ships_template_not_agent(self):
        """A plugin agent would be snapshotted per session and miss key rotations."""
        self.assertFalse((ROOT / "agents" / "kb-qa.md").exists())
        self.assertEqual(install_qa_lock.KB_QA_TEMPLATE, ROOT / "templates" / "kb-qa.md")
        tpl = (ROOT / "templates" / "kb-qa.md").read_text(encoding="utf-8")
        self.assertIn("name: kb-qa", tpl)
        self.assertIn("QA_PASSKEY: __QA_PASSKEY__", tpl)

    def test_malformed_stored_key_is_rejected_even_if_matching(self):
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        self.key_path.write_text("__QA_PASSKEY__\n", encoding="utf-8")
        ok, reason = kb_qa_otp.verify_passkey("__QA_PASSKEY__")
        self.assertFalse(ok)
        self.assertIn("malformed", reason)

    def test_sync_failure_reports_message_but_never_fails_session_start(self):
        import io
        err = io.StringIO()
        boom = PermissionError("cannot write kb-qa.md copy")
        with mock.patch.object(kb_qa_otp, "ensure_and_inject_passkey", side_effect=boom), \
                mock.patch.object(sys, "stderr", err):
            self.assertEqual(kb_qa_otp.main(["--sync"]), 0)
        self.assertIn("PermissionError: cannot write kb-qa.md copy", err.getvalue())

    def test_sync_rejects_unknown_args(self):
        self.assertEqual(kb_qa_otp.main([]), 2)
        self.assertFalse(self.user_agent.exists())


class GuardTests(unittest.TestCase):
    def _qa(self, agent_type):
        return guard.evaluate_claude({
            "tool_name": "mcp__plugin_kanban-board_kanban__kanban_qa",
            "tool_input": {}, "agent_type": agent_type,
        })[0]

    @staticmethod
    def _captured(name):
        """Real Claude Code PreToolUse payloads (tests/fixtures/hook_payloads), retargeted at kanban_qa."""
        p = json.loads((ROOT / "tests" / "fixtures" / "hook_payloads" / name).read_text(encoding="utf-8"))
        p["tool_name"] = "mcp__plugin_kanban-board_kanban__kanban_qa"
        p["tool_input"] = {}
        return p

    def test_user_level_kb_qa_may_certify(self):
        self.assertTrue(self._qa("kb-qa"))

    def test_captured_plugin_namespaced_payload_may_not_certify(self):
        """Real payload shape for a plugin agent: the plugin no longer ships kb-qa, so this is a lookalike."""
        payload = self._captured("pretooluse_plugin_kb_qa.json")
        self.assertEqual(payload["agent_type"], "kanban-board:kb-qa")
        self.assertFalse(guard.evaluate_claude(payload)[0])

    def test_template_edits_blocked(self):
        for tool in ("Write", "Edit"):
            ok, _ = guard.evaluate_claude({"tool_name": tool,
                                           "tool_input": {"file_path": "C:/Projects/kanbanBoard/templates/kb-qa.md"}})
            self.assertFalse(ok, tool)

    def test_captured_main_session_payload_may_not_certify(self):
        payload = self._captured("pretooluse_main_session.json")
        self.assertNotIn("agent_type", payload)
        ok, reason = guard.evaluate_claude(payload)
        self.assertFalse(ok)
        self.assertIn("main-agent", reason)

    def test_lookalike_agent_types_blocked(self):
        for bad in ("", "Explore", "other-plugin:kb-qa", "kb-qa-evil", "kanban-board:kb-qa2"):
            self.assertFalse(self._qa(bad), bad)

    def test_shell_forging_paths_blocked(self):
        for cmd in (
            'python -c "import kb_qa_otp as k; k.write_passkey(\'abcd1234\')"',
            "python -c \"from kb_qa_otp import generate_passkey\"",
            "python -c \"__import__('kb_qa_otp')\"",
            "python kb_qa_otp.py --sync",
            "python scripts/install_qa_lock.py --rotate-key",
            "python -I C:/Projects/kanbanBoard/scripts/install_qa_lock.py",
        ):
            self.assertIsNotNone(guard.check_command(cmd), cmd)

    def test_ordinary_commands_mentioning_files_still_allowed(self):
        for cmd in (
            "git add kb_qa_otp.py scripts/install_qa_lock.py",
            "python -m pytest tests/test_v27_qa_otp.py -q",
            'git commit -m "fix: inject QA passkey into plugin cache"',
        ):
            self.assertIsNone(guard.check_command(cmd), cmd)


class DenyRuleTests(unittest.TestCase):
    def test_no_write_path_rules_and_stale_ones_removed(self):
        self.assertFalse([r for r in install_qa_lock.CLAUDE_DENY_RULES if r.startswith("Write(")])
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".claude").mkdir()
            settings = home / ".claude" / "settings.json"
            settings.write_text(json.dumps({"permissions": {"deny": [
                "Bash(rm:*)", "Write(**/kanbanBoard/board/**)", "Write(**/.kanban/board/**)"]}}), encoding="utf-8")
            with mock.patch.object(Path, "home", return_value=home):
                install_qa_lock.install_claude_permissions_deny()
            deny = json.loads(settings.read_text(encoding="utf-8"))["permissions"]["deny"]
        self.assertIn("Bash(rm:*)", deny)
        self.assertIn("Edit(**/kanbanBoard/board/**)", deny)
        self.assertFalse([r for r in deny if r.startswith("Write(")])

    def test_allow_rules_are_exact_qa_and_doc_tools_only(self):
        # Exactly kanban_qa and kanban_doc (QA.md notebook): no wildcard, no other kanban tool.
        self.assertEqual(install_qa_lock.CLAUDE_ALLOW_RULES,
                         ["mcp__plugin_kanban-board_kanban__kanban_qa",
                          "mcp__plugin_kanban-board_kanban__kanban_doc"])
        self.assertFalse(any("*" in r for r in install_qa_lock.CLAUDE_ALLOW_RULES))

    def test_allow_rule_merged_once_and_existing_entries_kept(self):
        rules = list(install_qa_lock.CLAUDE_ALLOW_RULES)
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".claude").mkdir()
            settings = home / ".claude" / "settings.json"
            settings.write_text(json.dumps({"model": "x", "permissions": {
                "allow": ["Bash(git status)"], "deny": ["Bash(rm:*)"]}}), encoding="utf-8")
            with mock.patch.object(Path, "home", return_value=home):
                install_qa_lock.install_claude_permissions_deny()
                install_qa_lock.install_claude_permissions_deny()
            data = json.loads(settings.read_text(encoding="utf-8"))
        perms = data["permissions"]
        self.assertEqual(perms["allow"], ["Bash(git status)", *rules])
        self.assertIn("Bash(rm:*)", perms["deny"])
        self.assertEqual(data["model"], "x")

    def test_allow_rule_added_when_settings_has_no_permissions(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".claude").mkdir()
            settings = home / ".claude" / "settings.json"
            settings.write_text("{}", encoding="utf-8")
            with mock.patch.object(Path, "home", return_value=home):
                install_qa_lock.install_claude_permissions_deny()
            perms = json.loads(settings.read_text(encoding="utf-8"))["permissions"]
        self.assertEqual(perms["allow"], list(install_qa_lock.CLAUDE_ALLOW_RULES))


class MarketplaceTests(unittest.TestCase):
    def test_marketplace_pins_plugin_to_matching_github_release_tag(self):
        mp = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        pj = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        root_pj = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        entry = next(p for p in mp["plugins"] if p["name"] == pj["name"])
        # HTTPS clone URL, not {"source": "github"}: that one clones over SSH, which fails
        # without an SSH key or where port 22 is blocked.
        self.assertEqual(entry["source"]["source"], "url")
        self.assertEqual(entry["source"]["url"], "https://github.com/japlie214-dot/kanbanBoard.git")
        self.assertEqual(entry["source"]["ref"], "v" + pj["version"])
        self.assertEqual(entry["version"], pj["version"])
        self.assertEqual(root_pj["version"], pj["version"])
        self.assertNotIn("local", mp["name"])

    def test_session_start_runs_passkey_sync(self):
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        sync_groups = [grp for grp in hooks["SessionStart"]
                       if any("kb_qa_otp.py\" --sync" in h["command"] for h in grp["hooks"])]
        self.assertEqual(len(sync_groups), 1)
        # No matcher: a resumed session (source "resume") must sync too, or a freshly
        # installed plugin's kb-qa keeps the __QA_PASSKEY__ placeholder until a cold start.
        self.assertNotIn("matcher", sync_groups[0])


if __name__ == "__main__":
    unittest.main()
