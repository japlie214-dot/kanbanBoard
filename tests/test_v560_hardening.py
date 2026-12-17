#!/usr/bin/env python3
"""tests/test_v560_hardening.py - v5.6 T016: loose ends from the QA rounds (positive + Pluto cases)."""
from __future__ import annotations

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
import kb_doc_hints as dh
import kb_history
import mcp_server

F1 = {"id": "F1", "severity": "P1", "category": "correctness", "file": "src/app.py", "line": 3,
      "summary": "Wrong total", "failure_scenario": "cart of 2 items -> total of 1 item"}
REPO = "C:/Projects/kanbanBoard"


def shell(cmd, tool="Bash", cwd=REPO):
    ok, msg = guard.evaluate_claude({"tool_name": tool, "tool_input": {"command": cmd}, "cwd": cwd})
    return ok, msg


class GuardSegmentTests(unittest.TestCase):
    def test_session_false_positives_now_pass(self):
        cmds = [
            # sed expression ('/' separators) next to a 'grep -r' in another command
            "cd /c/Projects/kanbanBoard; sed -i 's/\"version\": \"5\\.6\\.0\"/\"version\": \"5.6.1\"/' plugin.json; "
            "grep -rn \"5\\.6\\.0\" .claude-plugin plugin.json",
            # Python heredoc: '**' unpacking on one line, a division on another
            "python - <<'EOF'\nd = {**base, 'x': 1}\nrate = round(a / b, 3)\nEOF",
            "python -c \"f(**kw); y = x ** 2 / 3\"",
            "grep -rn \"answer\" kb.py tests/test_v560_qa_outcomes.py",
            "ls src/**/*.py",
            "grep -r TODO src/*",
            "python -c \"import os; [print(r) for r, d, f in os.walk('src')]\"",
            "python -c \"from pathlib import Path; print(list(Path('tests').rglob('*.py')))\"",
            "echo ${PWD} && ls ${PWD}/tests",
            "python -c \"import os; print(os.sep.join(['a', 'b']))\"",
            "python -c \"import os; [1 for _ in os.walk(os.path.join('src', 'x'))]\"",
            "node -e \"require('fs').readdirSync('src', {recursive:true})\"",
            # C224 F5: code words inside search text are text, not a root
            "grep -rn \"os.sep\" hooks",
            "rg \"\\.anchor\" hooks",
            "grep -rn \"path.parse\" resources",
            "tar -czf dist/out.tgz src",
            # C225 F7: home-call spellings inside search text
            "rg \"Path.home()\" hooks",
            "grep -rn \"expanduser('~')\" hooks",
            "grep -rn \"os.homedir()\" resources",
        ]
        for cmd in cmds:
            ok, msg = shell(cmd)
            self.assertTrue(ok, f"{cmd!r} -> {msg}")

    def test_pluto_real_recursive_reads_still_blocked(self):
        home = os.path.expanduser("~")
        for cmd, cwd in (("grep -r QA_PASSKEY /", REPO), ("grep -rn PASSKEY ~", REPO), ("rg QA_PASSKEY ~/.claude", REPO),
                         ("Get-ChildItem ~/.claude -Recurse | Get-Content", REPO), ("cd ~; rg QA_PASSKEY", REPO),
                         ("rg QA_PASSKEY", home), ("find / -name '*.md' -exec cat {} +", REPO),
                         # C219: root and recursive tool joined across pipes, xargs, quotes and continuations
                         ("echo ~ | xargs grep -r QA_PASSKEY", REPO), ("echo ~ | xargs find", REPO),
                         (f"'{home}' | Get-ChildItem -Recurse", REPO), ('grep -r QA_PASSKEY "x;y" ~', REPO),
                         ("Get-ChildItem -Recurse `\n ~", REPO), ("grep -rl QA_PASSKEY $(echo ~)", REPO),
                         ("printf '.qa_passkey' | xargs -I% cat ~/.kanban/%", REPO),
                         ("ls ~/.kanban/ | xargs -I{} cat ~/.kanban/{}", REPO),
                         ("cat ~/.kanban/$f", REPO), ("Get-ChildItem ~ -Include **/.qa_* -Recurse", REPO),
                         # C220 F6-F8: remaining root and home spellings
                         ("grep -r QA_PASSKEY /,", REPO), ("grep -r QA_PASSKEY //", REPO),
                         ("grep -r QA_PASSKEY \\\\", REPO), ("grep -r QA_PASSKEY /*", REPO),
                         ("Get-ChildItem C: -Recurse", REPO), ("Get-ChildItem C:\\ -Recurse", REPO),
                         ("grep -r QA_PASSKEY C:/*", REPO), ("grep -r QA_PASSKEY ${HOME}", REPO),
                         ("grep -r QA_PASSKEY ~/*", REPO), ("Get-ChildItem -Recurse ~\\*", REPO),
                         ("python -c \"import os; [print(r) for r, d, f in os.walk(os.path.expanduser('~'))]\"", REPO),
                         ("python -c \"from pathlib import Path; print(list(Path.home().rglob('.qa_*')))\"", REPO),
                         ("python -c \"import os, glob; glob.glob(os.environ['USERPROFILE'] + '/**', recursive=True)\"", REPO),
                         # C223: os.sep as the root, escaped quotes, Node recursion
                         ("python -c \"import os; [1 for _ in os.walk(os.sep)]\"", REPO),
                         ("python -c \"import os; [1 for _ in os.walk(os.path.abspath(os.sep))]\"", REPO),
                         ("python -c \"import os; [1 for _ in os.walk(os.path.expanduser(\\\"~/\\\"))]\"", REPO),
                         ("python -c \"from pathlib import Path; list(Path('/').rglob('.qa_*'))\"", REPO),
                         ("node -e \"require('fs').readdirSync(require('os').homedir(), {recursive:true})\"", REPO),
                         # C224: PowerShell/.NET/Node root spellings, AllDirectories, copytree, tar, aliased home
                         ("Get-ChildItem ([System.IO.Path]::GetPathRoot($PWD)) -Recurse", REPO),
                         ("Get-ChildItem (Split-Path -Qualifier $PWD) -Recurse", REPO),
                         ("node -e \"const p=require('path'); require('fs').readdirSync(p.parse(process.cwd()).root, {recursive:true})\"", REPO),
                         ("[IO.Directory]::EnumerateFiles('C:\\', '*', 'AllDirectories')", REPO),
                         ("[IO.Directory]::GetFiles($HOME, '*', [IO.SearchOption]::AllDirectories)", REPO),
                         ("python -c \"import os, shutil; shutil.copytree(os.path.expanduser('~'), 'out')\"", REPO),
                         ("tar -cf out.tar ~", REPO),
                         ("python -c \"from pathlib import Path as P; list(P.home().rglob('*'))\"", REPO),
                         # C225 F8
                         ("node -e \"require('fs').readdirSync(require('path').parse(process.cwd()).root, {recursive:true})\"", REPO),
                         ("Get-ChildItem ([Environment]::GetFolderPath('UserProfile')) -Recurse", REPO)):
            for tool in ("Bash", "PowerShell"):
                with self.subTest(tool=tool, cmd=cmd):
                    ok, _ = shell(cmd, tool, cwd)
                    self.assertFalse(ok, f"{tool}: {cmd}")


class LintHintTests(unittest.TestCase):
    def test_more_verify_headings(self):
        for heading in ("## Test commands", "## Running tests", "## Build and test", "### Checks", "## Run the tests",
                        "## Developer commands"):
            self.assertTrue(dh.has_verify_commands(f"{heading}\n```bash\nmake test\n```\n"), heading)
        self.assertFalse(dh.has_verify_commands("## Testimonials\n`great tool`\n"))

    def test_unreadable_doc_warns_instead_of_aborting(self):
        d = Path(tempfile.mkdtemp(prefix="kb_lint_bad_"))
        try:
            board = d / "board"
            kb.api_init("demo", "core", board)
            kb.api_init("other", "main", board)
            (board / "demo" / "project.md").write_bytes(b"---\nname: demo\n---\n\xff\xfe\xfa broken")
            warn = kb.api_lint(board)["warnings"]
            self.assertTrue(any("demo/project.md: unreadable" in w for w in warn), warn)
            self.assertTrue(any("other/project.md: no verify commands" in w for w in warn), warn)  # lint went on
        finally:
            shutil.rmtree(d, ignore_errors=True)


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="kb_hard_"))
        self.board = self.dir / "board"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "app.py").write_text("v1\n", encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"KANBAN_WORKSPACE_ROOT": str(self.dir), "KANBAN_QA_SECRET": "",
                                                "KANBAN_QA_SECRET_FILE": str(self.dir / "no-secret")})
        self.env.start()
        kb.api_init("demo", "core", self.board)
        self.ref = kb.api_create("demo/core/T001", "Hardening", self.board)["ref"]
        kb.api_ticket_edit(self.ref, board=self.board, outcome="Totals are correct for every cart.", scope="- src/app.py",
                           plan="- [ ] A1 [START] Step one\n- [ ] A2 [after:A1] [ACCEPTANCE:MANDATORY] Final step\n",
                           prove="```bash\npytest\n```")
        kb.api_move(self.ref, "build", "start", self.board, agent_id="worker")
        self._submit()
        self.sent = []
        self.patch = mock.patch.object(mcp_server, "send_tool_result",
                                       side_effect=lambda req_id, text, is_error=False, extra_result=None: self.sent.append((text, is_error)))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.env.stop()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _submit(self):
        kb.api_checkpoint(self.ref, checked_nodes=["A1", "A2"], node_proofs={"A1": "ran one", "A2": "ran two"},
                          files=["src/app.py"], board=self.board)
        kb.api_move(self.ref, "verify", "ready", self.board)

    def _meta(self):
        return kb.parse_frontmatter(kb.resolve_ref(self.ref, self.board).read_text(encoding="utf-8"))[0]

    def _qa(self, args):
        with mock.patch.object(mcp_server.kb_qa_otp, "passkey_role", return_value=("qa", "")):
            mcp_server.handle_tool_call(len(self.sent) + 1, "kanban_qa", dict(args, qa_passkey="x"), self.board, mode="qa")
        return self.sent[-1]

    def test_mcp_finding_outcomes_and_rulings_pass_through(self):
        """C216 F6: the MCP layer forwards finding_outcomes and rulings."""
        qa = kb.api_qa_start(self.ref, self.board)
        text, err = self._qa({"action": "reject", "ref": self.ref, "qa_nonce": qa["qa_nonce"], "note": "bug", "findings": [F1]})
        self.assertFalse(err, text)
        mcp_server.handle_tool_call(90, "kanban_update", {"ref": self.ref, "finding_outcomes": {
            "F1": {"outcome": "disputed", "note": "the spec rounds per line, see docs/rounding.md"}}}, self.board)
        text, err = self.sent[-1]
        self.assertFalse(err, text)
        self.assertIn("Answered QA findings: F1=disputed", text)
        self._submit()
        qa = kb.api_qa_start(self.ref, self.board)
        text, err = self._qa({"action": "reject", "ref": self.ref, "qa_nonce": qa["qa_nonce"], "note": "still bad",
                              "findings": [F1]})
        self.assertTrue(err)  # rulings missing
        text, err = self._qa({"action": "reject", "ref": self.ref, "qa_nonce": qa["qa_nonce"], "note": "still bad", "findings": [F1],
                              "rulings": [{"id": "F1", "ruling": "upheld", "note": "cart of 2 still totals 1 item"}]})
        self.assertFalse(err, text)
        self.assertEqual(kb_history.read_history(self.ref, self.board)[-1]["rulings"][0]["ruling"], "upheld")

    def test_human_decision_clears_flags_in_the_move_write(self):
        """C210 F11: no second write after the move; a crash between them can no longer leave the flag."""
        path = kb.resolve_ref(self.ref, self.board)
        kb.api_move(self.ref, "blocked", "parked", self.board, caller_is_qa=True)
        meta, body = kb.parse_frontmatter(path.read_text(encoding="utf-8"))
        meta["human_required"] = True
        kb.kb_fs.atomic_write_text(path, kb.render_frontmatter(meta, body))
        writes = []
        real = kb.kb_fs.atomic_write_text
        with mock.patch.object(kb.kb_fs, "atomic_write_text", side_effect=lambda p, *a, **k: (writes.append(Path(p)), real(p, *a, **k))[1]):
            kb.api_human_decide(self.ref, "approve", "Pat", "Product owner chose per-line rounding", self.board)
        self.assertEqual(sum(1 for w in writes if w == path), 1)
        meta = self._meta()
        self.assertEqual(meta["status"], "done")
        self.assertNotIn("human_required", meta)
        self.assertEqual((str(meta["manual_approval"]).lower(), meta["approved_by"]), ("true", "Pat"))


if __name__ == "__main__":
    unittest.main()
