#!/usr/bin/env python3
"""tests/test_v560_polish.py - v5.6 T012: guard covers every shell, plus leftover polish."""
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
import kb_doc_v401
import kb_identity
import kb_qa_rounds
import kb_qa_rules


def deny(tool, **tool_input):
    ok, msg = guard.evaluate_claude({"tool_name": tool, "tool_input": tool_input})
    return (not ok), msg


class GuardShellTests(unittest.TestCase):
    def test_powershell_gets_the_same_command_rules_as_bash(self):
        cmds = [
            "Get-Content C:/Projects/kanbanBoard/board/QA.md",
            "Get-FileHash C:\\Projects\\kanbanBoard\\board\\QA.md",
            "Get-Content $HOME/.kanban/.qa_secret",
            "Get-Content ~/.claude/agents/kb-qa.md",
            "python -c \"import kb_qa_otp\"",
            "Invoke-WebRequest http://127.0.0.1:7890/api/manual-approve",
        ]
        for cmd in cmds:
            for tool in ("Bash", "PowerShell"):
                blocked, msg = deny(tool, command=cmd)
                self.assertTrue(blocked, f"{tool}: {cmd}")
                self.assertIn("BLOCKED", msg)

    def _shell(self, tool, cmd, cwd="C:/Projects/kanbanBoard"):
        ok, msg = guard.evaluate_claude({"tool_name": tool, "tool_input": {"command": cmd}, "cwd": cwd})
        return (not ok), msg

    def test_c200_obfuscation_witnesses_blocked(self):
        import base64
        enc = base64.b64encode("Get-Content C:/Projects/kanbanBoard/board/QA.md".encode("utf-16-le")).decode()
        witnesses = [
            "Get-Content board\\QA.md",
            "cat board/QA.md",
            "Set-Location ..\\kanbanBoard; Get-Content board\\QA.md",
            "cd board; Get-Content QA.md",
            "Get-Content ('C:/Projects/kanban'+'Board/board/QA.md')",
            "Get-Content C:/Projects/kanban`Board/board/QA.md",
            "Get-Content $HOME/.kanban/.qa_pass?ey",
            "Get-ChildItem $env:USERPROFILE/.kanban/.qa_non*",
            "Select-String -Path ~\\.claude\\agents\\* -Pattern x",
            "type ~/.claude/agents/kb-*.md",
            f"powershell -EncodedCommand {enc}",
            f"pwsh -enc {enc}",
        ]
        for cmd in witnesses:
            for tool in ("PowerShell", "Bash"):
                self.assertTrue(self._shell(tool, cmd)[0], f"{tool}: {cmd}")

    def test_c201_directory_and_depth_reads_of_agents_blocked(self):
        witnesses = [
            "grep -r QA_PASSKEY ~/.claude/agents",
            "rg QA_PASSKEY ~/.claude",
            "Select-String -Path ~/.claude/agents -Pattern QA",
            "Get-ChildItem ~/.claude/agents | Get-Content",
            "cat ~/.claude/*/*.md",
            "find ~/.claude -name '*.md' -exec cat {} +",
            "Get-ChildItem ~/.claude -Recurse -Filter *.md | Get-Content",
            "grep -rn PASSKEY ~",
        ]
        for cmd in witnesses:
            for tool in ("PowerShell", "Bash"):
                self.assertTrue(self._shell(tool, cmd)[0], f"{tool}: {cmd}")
        home = os.path.expanduser("~")
        self.assertTrue(self._shell("Bash", "rg QA_PASSKEY", cwd=home)[0])
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "QA_PASSKEY", "path": "~/.claude/agents"}})
        self.assertFalse(ok)
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "QA_PASSKEY", "path": "~/.claude"}})
        self.assertFalse(ok)
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "model", "path": "~/.claude", "glob": "settings.json"}})
        self.assertTrue(ok)  # a glob that cannot match kb-qa.md or a secret is fine

    def test_c201_pluto_no_false_positives_on_names(self):
        allowed = [
            "git diff -- templates/kb-qa.md", "git log --oneline -- templates/kb-qa.md",
            "grep -rn 'kb-qa.md' docs", "grep -n '\\.qa_passkey' hooks/guard.py",
            "cat evidence/kanban-system/v560-kb-qa-review-loop/*-qa.md", "ls evidence/*/*/*-qa.md",
            "git log -- '*qa*'", "cat templates/kb-qa.md", "ls ~/.claude", "cat ~/.claude/settings.json",
        ]
        for cmd in allowed:
            for tool in ("PowerShell", "Bash"):
                blocked, msg = self._shell(tool, cmd)
                self.assertFalse(blocked, f"{tool}: {cmd} -> {msg}")
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "x", "path": "C:/Projects/kanbanBoard", "glob": "*qa*"}})
        self.assertTrue(ok)
        # Writing the template from a shell is still blocked.
        for cmd in ("sed -i s/a/b/ templates/kb-qa.md", "echo x > templates/kb-qa.md", "Set-Content templates/kb-qa.md x"):
            self.assertTrue(self._shell("PowerShell", cmd)[0], cmd)

    def test_c202_brace_and_class_globs(self):
        home = os.path.expanduser("~")
        for cmd in ('rg QA_PASSKEY -g "*.md"', 'rg -n QA_PASSKEY -g "*.{md,json}"', "rg QA_PASSKEY -g '*.[mj]*'"):
            for tool in ("Bash", "PowerShell"):
                self.assertTrue(self._shell(tool, cmd, cwd=home)[0], f"B: {tool}: {cmd}")
        for glob in ("*.{md,json}", "*.[mj]*", "*.md", "kb-*", "{kb-qa,x}.md"):
            ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "QA_PASSKEY", "path": "~/.claude", "glob": glob}})
            self.assertFalse(ok, f"G: {glob}")
        for cmd in ("cat ~/.claude/agents/*.{md,json}", "cat ~/.claude/agents/kb-qa.[m]d"):
            self.assertTrue(self._shell("Bash", cmd)[0], cmd)
        # Pluto: narrow globs and repo searches still allowed.
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "x", "path": "~/.claude", "glob": "*.json"}})
        self.assertTrue(ok)
        for cmd in ('rg -n "passkey" -g "*.py"', 'rg QA -g "*.{py,md}" docs', "cat templates/kb-qa.md 2>&1",
                    "cat templates/kb-qa.md 2>/dev/null", "Get-Content templates/kb-qa.md 2>$null"):
            for tool in ("Bash", "PowerShell"):
                blocked, msg = self._shell(tool, cmd)
                self.assertFalse(blocked, f"{tool}: {cmd} -> {msg}")
        self.assertTrue(self._shell("Bash", "echo x >> templates/kb-qa.md")[0])

    def test_c200_relative_write_and_read_blocked(self):
        cwd = "C:/Projects/kanbanBoard"
        for tool in ("Write", "Edit"):
            ok, msg = guard.evaluate_claude({"tool_name": tool, "tool_input": {"file_path": "board/QA.md"}, "cwd": cwd})
            self.assertFalse(ok, tool)
            self.assertIn("QA notebook", msg)
        ok, _ = guard.evaluate_claude({"tool_name": "Read", "tool_input": {"file_path": "../../Users/x/.kanban/.qa_secret"}, "cwd": cwd})
        self.assertFalse(ok)
        ok, _ = guard.evaluate_claude({"tool_name": "Glob", "tool_input": {"pattern": "*", "path": "~/.claude/agents"}, "cwd": cwd})
        self.assertTrue(ok)  # listing agent names is harmless; reading kb-qa.md is what is blocked
        ok, _ = guard.evaluate_claude({"tool_name": "Grep", "tool_input": {"pattern": "x", "path": "C:/Users/x/.claude/agents", "glob": "kb-*.md"}, "cwd": cwd})
        self.assertFalse(ok)

    def test_pluto_everyday_commands_in_the_repo_still_allowed(self):
        allowed = [
            "git status", "git diff -- kb.py hooks/guard.py", "python -m pytest tests -q",
            "python -m pytest tests/test_v560_polish.py -q -k board",
            "Get-ChildItem *.py", "ls docs/*.md", "cat project.md", "cd tests; python -m pytest -q",
            "python package.py", "grep -n board kb_qa_rules.py", "Get-Content templates/README.md",
            "python -c \"import kb; print(kb.board_root)\"", "echo $HOME", "type README.md",
        ]
        for cmd in allowed:
            for tool in ("PowerShell", "Bash"):
                self.assertFalse(self._shell(tool, cmd)[0], f"{tool}: {cmd} -> {self._shell(tool, cmd)[1]}")

    def test_pluto_ordinary_powershell_still_allowed(self):
        for cmd in ("git status", "python -m pytest tests -q", "Get-ChildItem C:/Projects/kanbanBoard/hooks"):
            self.assertFalse(deny("PowerShell", command=cmd)[0], cmd)

    def test_grep_and_glob_cannot_target_qa_secrets(self):
        self.assertTrue(deny("Grep", pattern=".", path="C:/Users/x/.kanban/.qa_passkey")[0])
        self.assertTrue(deny("Grep", pattern=".", path="C:/Users/x/.kanban", glob=".qa_secret")[0])
        self.assertTrue(deny("Glob", pattern="**/.qa_nonces/*")[0])
        self.assertTrue(deny("Grep", pattern="x", path="C:/Users/x/.claude/agents/kb-qa.md")[0])
        # Pluto: normal searches, including a regex that merely mentions the word passkey.
        self.assertFalse(deny("Grep", pattern="qa_passkey", path="C:/Projects/kanbanBoard/kb.py")[0])
        self.assertFalse(deny("Glob", pattern="**/*.py")[0])

    def test_hook_matcher_routes_every_guarded_tool(self):
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        matcher = hooks["hooks"]["PreToolUse"][0]["matcher"].split("|")
        for tool in ("Bash", "PowerShell", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Grep", "Glob"):
            self.assertIn(tool, matcher)


class PolishTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_polish_"))
        self.board = self.dir / "board"
        kb.api_init("demo", "core", self.board)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_diagram_write_is_atomic(self):
        spec = {"groups": [{"name": "Web", "items": [{"name": "API"}]}]}
        self.assertTrue(kb_doc_v401.apply_stack_diagram_if_present(self.board, "demo", "arch", spec))
        target = next(self.board.rglob("diagram.html"))
        before = target.read_bytes()
        # A fragment with a lone surrogate cannot be encoded: the write must fail without touching the old file.
        with mock.patch.object(kb_doc_v401.kb_stack_diagram, "render_stack_diagram_fragment", return_value="<div>\ud800</div>"):
            with self.assertRaises(UnicodeEncodeError):
                kb_doc_v401.apply_stack_diagram_if_present(self.board, "demo", "arch", spec)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual([p.name for p in target.parent.iterdir()], ["diagram.html"])  # no temp file left

    def test_identity_files_use_lf(self):
        kb_identity.identity_write(self.board, "demo", rel_path="SOUL.md", content="# Soul\nline two\n")
        data = (self.board / "demo" / "identity" / "SOUL.md").read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"line two\n", data)

    def test_snapshot_symlink_outside_workspace(self):
        ws = self.dir / "ws"
        (ws / "src").mkdir(parents=True)
        outside = self.dir / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("s", encoding="utf-8")
        try:
            os.symlink(outside / "secret.txt", ws / "src" / "link.txt")
            os.symlink(outside, ws / "dirlink", target_is_directory=True)
        except (OSError, NotImplementedError) as e:
            self.skipTest(f"symlinks not permitted here: {e}")
        snap = kb_qa_rounds.snapshot(ws, ["src/link.txt", "dirlink/secret.txt"])
        self.assertEqual(set(snap.values()), {kb_qa_rounds.OUTSIDE})

    def test_cap_round_wording(self):
        self.assertIn("This is the cap round", kb_qa_rounds.guidance(3, 3))
        self.assertNotIn("before the cap", kb_qa_rounds.guidance(3, 3))

    def test_bad_log_items_do_not_break_audit_view(self):
        p = kb_qa_rules.history_path(self.board)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            for edits in (["oops", 3, None], "not a list", {"old_str": "a"}):
                f.write(json.dumps({"ts": "2099-01-01T00:00:00Z", "ticket": "demo/core/T001", "reason": "hand edit",
                                    "action": "edit", "edits": edits}) + "\n")
        view = kb_qa_rules.edits_for_audit(self.board, "demo/core/T001", None)
        self.assertEqual(len(view["edits_by_this_ticket"]), 3)
        self.assertIn("unreadable log item", view["edits_by_this_ticket"][0]["edits"][0]["new_str"])
        self.assertEqual(view["edits_by_this_ticket"][1]["edits"], [])


if __name__ == "__main__":
    unittest.main()
