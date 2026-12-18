#!/usr/bin/env python3
"""tests/test_v500_identity_and_hooks.py — Positive + Pluto Negative tests for KanbanBoard v5.0.0."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_identity
import kb_identity_hook
from scripts import wire_v500


class TestIdentityCoreAndHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.board = self.base / "board"
        self.board.mkdir(parents=True)
        (self.board / "kanban-system").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_batch_write_content_and_source_path_and_targeted_read(self):
        scratch = self.base / "scratch_button.html"
        scratch.write_text(
            '<button class="pill">Save</button><script>alert(1)</script><img src="https://evil.test/x.png" onerror="boom()">',
            encoding="utf-8",
        )
        res = kb_identity.identity_write(
            self.board,
            "kanban-system",
            files=[
                {"rel_path": "SOUL.md", "content": "# SOUL\nGrounded local workshop."},
                {"rel_path": "CRAFT.md", "content": "# CRAFT\nPython stdlib only."},
                {"rel_path": "ui/UI.md", "content": "# UI\nCalm hairline precision."},
                {"rel_path": "ui/colors.css", "content": ":root { --bg: #08090D; --accent: #3B82F6; }"},
                {"rel_path": "ui/components/button.html", "source_path": str(scratch)},
                {"rel_path": "voice/VOICE.md", "content": "# Voice\nFact -> Constraint -> Next Move."},
                {"rel_path": "voice/glossary.md", "content": "- **Case:** QA verdict."},
                {"rel_path": "audio/AUDIO.md", "content": "# Audio\nCrisp mechanical click."},
            ],
        )
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["saved"]), 8)
        self.assertIn("soul", res["budgets"])
        self.assertEqual(res["url"], "/identity/kanban-system")

        targeted = kb_identity.identity_read(
            self.board, "kanban-system", paths=["ui/colors.css", "ui/components/*"]
        )
        self.assertIn("ui/colors.css", targeted["files"])
        btn = targeted["files"]["ui/components/button.html"]
        self.assertIn('<button class="pill">Save</button>', btn)
        self.assertNotIn("<script", btn.lower())
        self.assertNotIn("onerror", btn.lower())
        self.assertNotIn("https://evil.test", btn)

        web = kb_identity.identity_web_payload(self.board, "kanban-system")
        self.assertTrue(web["expressed"])
        self.assertEqual(web["expressed_layers"], ["soul", "craft", "ui", "voice", "audio"])
        self.assertEqual(len(web["ui"]["colors"]), 2)
        self.assertEqual(web["custom_layers"][0]["name"], "audio")

        doc_block = kb_identity.build_kb_doc_identity_block(self.board, "kanban-system")
        self.assertIn("Grounded local workshop.", doc_block)
        self.assertIn("Fact -> Constraint -> Next Move.", doc_block)
        self.assertIn("QA verdict.", doc_block)

    def test_02_delta_edit_and_delete(self):
        kb_identity.identity_write(
            self.board, "kanban-system", rel_path="ui/colors.css", content=":root { --accent: #3B82F6; --ok: #10B981; }"
        )
        kb_identity.identity_edit(
            self.board,
            "kanban-system",
            "ui/colors.css",
            edits=[{"old_str": "--accent: #3B82F6;", "new_str": "--accent: #2563EB;"}],
        )
        rd = kb_identity.identity_read(self.board, "kanban-system", paths=["ui/colors.css"])
        self.assertIn("--accent: #2563EB;", rd["files"]["ui/colors.css"])
        self.assertIn("--ok: #10B981;", rd["files"]["ui/colors.css"])

        with self.assertRaises(ValueError):
            kb_identity.identity_edit(
                self.board, "kanban-system", "ui/colors.css", edits=[{"old_str": "--nope", "new_str": "x"}]
            )
        kb_identity.identity_write(self.board, "kanban-system", rel_path="SOUL.md", content="dup dup")
        with self.assertRaises(ValueError):
            kb_identity.identity_edit(
                self.board, "kanban-system", "SOUL.md", edits=[{"old_str": "dup", "new_str": "one"}]
            )

        d = kb_identity.identity_delete(self.board, "kanban-system", rel_path="ui/colors.css")
        self.assertEqual(d["deleted"], ["ui/colors.css"])

    def test_03_pluto_negative_validation_and_atomicity(self):
        with self.assertRaises(ValueError):
            kb_identity.identity_write(self.board, "kanban-system", rel_path="../secret.md", content="bad")

        sp = self.base / "a.md"
        sp.write_text("hi", encoding="utf-8")
        with self.assertRaises(ValueError):
            kb_identity.identity_write(
                self.board,
                "kanban-system",
                files=[{"rel_path": "SOUL.md", "content": "hi", "source_path": str(sp)}],
            )

        with self.assertRaises(ValueError):
            kb_identity.identity_write(
                self.board,
                "kanban-system",
                files=[{"rel_path": "SOUL.md", "source_path": str(self.base / "missing.md")}],
            )

        with self.assertRaises(ValueError) as ctx:
            kb_identity.identity_write(
                self.board,
                "kanban-system",
                files=[
                    {"rel_path": "CRAFT.md", "content": "Valid craft"},
                    {"rel_path": "SOUL.md", "content": "x" * 9001},
                ],
            )
        self.assertIn("9000", str(ctx.exception))
        self.assertFalse((self.board / "kanban-system" / "identity" / "CRAFT.md").exists())

        big = self.base / "big.css"
        big.write_text("a" * (kb_identity.MAX_SOURCE_FILE_BYTES + 10), encoding="utf-8")
        with self.assertRaises(ValueError):
            kb_identity.identity_write(
                self.board, "kanban-system", files=[{"rel_path": "ui/colors.css", "source_path": str(big)}]
            )

    def test_04_five_split_hooks_git_root_and_agy_compaction(self):
        repo = self.base / "my-renamed-folder"
        sub = repo / "src" / "deep"
        sub.mkdir(parents=True)
        subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@t.local"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Tester"], check=True)
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
        root_sha = subprocess.run(
            ["git", "-C", str(repo), "rev-list", "--max-parents=0", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        (self.board / "kanban-system" / ".project.json").write_text(
            json.dumps({"root_commit": root_sha}), encoding="utf-8"
        )

        kb_identity.identity_write(
            self.board,
            "kanban-system",
            files=[
                {"rel_path": "SOUL.md", "content": "Soul conviction."},
                {"rel_path": "ui/UI.md", "content": "UI visual philosophy."},
                {"rel_path": "ui/colors.css", "content": ":root { --bg: #08090D; }"},
            ],
        )

        cc_soul = kb_identity_hook.run_hook("soul", {"cwd": str(sub)}, board=self.board, harness="cc")
        self.assertIn("Soul conviction.", cc_soul["hookSpecificOutput"]["additionalContext"])

        cc_ui = kb_identity_hook.run_hook("ui", {"cwd": str(sub)}, board=self.board, harness="cc")
        ui_ctx = cc_ui["hookSpecificOutput"]["additionalContext"]
        self.assertIn("UI visual philosophy.", ui_ctx)
        self.assertIn("ui/colors.css", ui_ctx)
        self.assertIn('kanban_project(action="identity"', ui_ctx)

        self.assertEqual(kb_identity_hook.run_hook("craft", {"cwd": str(sub)}, board=self.board, harness="cc"), {})
        self.assertEqual(kb_identity_hook.run_hook("custom", {"cwd": str(sub)}, board=self.board, harness="cc"), {})

        state_file = self.base / "agy_steps.json"
        agy_start = kb_identity_hook.run_hook(
            "soul", {"conversationId": "c1", "workspacePaths": [str(sub)]},
            board=self.board, harness="auto", agy_state_path=state_file,
        )
        self.assertIn("Soul conviction.", agy_start["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertEqual(
            kb_identity_hook.run_hook(
                "soul", {"conversationId": "c1", "workspacePaths": [str(sub)], "initialNumSteps": 2},
                board=self.board, harness="auto", agy_state_path=state_file,
            ),
            {},
        )
        self.assertEqual(
            kb_identity_hook.run_hook(
                "soul", {"conversationId": "c1", "workspacePaths": [str(sub)], "initialNumSteps": 6},
                board=self.board, harness="auto", agy_state_path=state_file,
            ),
            {},
        )
        agy_compact = kb_identity_hook.run_hook(
            "soul", {"conversationId": "c1", "workspacePaths": [str(sub)], "initialNumSteps": 1},
            board=self.board, harness="auto", agy_state_path=state_file,
        )
        self.assertIn("Soul conviction.", agy_compact["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_05_wire_v500_matches_live_3cc1ce1_anchors_idempotently(self):
        # 1. viewer.py live anchor
        sample_viewer = (
            'import kb_version\n'
            'server_version = "KanbanViewer/4.0.2"\n'
            '        if path == "/api/ticket":\n'
            '            return self._json(200, {}, head)\n'
        )
        v1 = wire_v500.patch_viewer(sample_viewer)
        v2 = wire_v500.patch_viewer(v1)
        self.assertEqual(v1, v2)
        self.assertIn('self._serve_file(REPO_ROOT / "resources" / "v500_identity.css"', v1)
        self.assertIn('self.server.board', v1)
        self.assertIn('KanbanViewer/5.0.0', v1)

        # 2. resources/app/shell.js live anchor (project-scoped topbar pill)
        sample_shell = (
            '    const docsBtn = document.getElementById("v42-docs-top-btn");\n'
            '    const docHref = docSlug ? `/doc/${encodeURIComponent(docSlug)}` : "#";\n'
            '      if (docsBtn) docsBtn.classList.add("v42-hidden");\n'
            '      if (docsBtn) {\n'
            '        docsBtn.setAttribute("href", docHref);\n'
            '        docsBtn.classList.remove("v42-hidden");\n'
            '      }\n'
            '        <span class="v42-hide-mini">v4.0.2</span>\n'
            '        <a id="v42-docs-top-btn" class="v42-pill v42-hidden" href="#" target="_blank" rel="noopener">Docs ↗</a>\n'
        )
        s1 = wire_v500.patch_shell_js(sample_shell)
        s2 = wire_v500.patch_shell_js(s1)
        self.assertEqual(s1, s2)
        self.assertIn('id="v42-identity-top-btn"', s1)
        self.assertNotIn('v42-nav-identity', s1)
        self.assertIn('v5.0.0', s1)

        # 3. mcp_server.py live anchor
        sample_mcp = (
            'import kb_version\n'
            'SERVER_VERSION = "4.0.2"\n'
            '                    "enum": ["version_history", "bump_version", "doc_config"],\n'
            '                "config": {"type": "object", "description": "Optional Boss config fields to update for action=\'doc_config\'"}\n'
            '            else:\n'
            '                send_tool_result(req_id, f"Unknown kanban_project action: {action}. Must be \'version_history\', \'bump_version\', or \'doc_config\'.", is_error=True)\n'
        )
        m1 = wire_v500.patch_mcp_server(sample_mcp)
        m2 = wire_v500.patch_mcp_server(m1)
        self.assertEqual(m1, m2)
        self.assertIn('"identity_write"', m1)
        self.assertIn('"identity_edit"', m1)
        self.assertIn('elif action == "identity_write":', m1)
        self.assertIn('SERVER_VERSION = "5.0.0"', m1)

        # 4. Strict CSP check on v500_identity.js
        id_js = (ROOT / "resources" / "v500_identity.js").read_text(encoding="utf-8")
        self.assertNotIn("style=", id_js)
        self.assertNotIn("alert(", id_js)

        # 5. kb_doc_runner identity call site wiring
        sample_runner = (
            'import kb_version\n'
            'def build_tell_prompt(board, project, version, shipped):\n'
            '    guide = kb_doc_v401.load_internal_prompt(REPO_ROOT, "tell")\n'
            '    header = f"{guide}\\n\\n---\\n\\n" if guide else ""\n'
            '    return (\n'
            '        header + "TELL "\n'
            '        f"CONTEXT_BUNDLE:\\n{json.dumps(bundle, indent=2, ensure_ascii=False)}\\n"\n'
            '    )\n'
        )
        r1 = wire_v500.patch_kb_doc_runner(sample_runner)
        r2 = wire_v500.patch_kb_doc_runner(r1)
        self.assertEqual(r1, r2)
        self.assertIn("def _append_identity_context(", r1)
        self.assertIn("return _append_identity_context(", r1)

    def test_06_viewer_identity_routes_and_pluto_400(self):
        import threading
        from urllib.error import HTTPError
        from urllib.request import urlopen
        import viewer

        (self.board / "kanban-system" / "core").mkdir(parents=True)
        kb_identity.identity_write(
            self.board,
            "kanban-system",
            files=[
                {"rel_path": "SOUL.md", "content": "# SOUL\nLocal workshop craft."},
                {"rel_path": "ui/colors.css", "content": ":root { --accent: #3B82F6; }"},
            ],
        )
        httpd = viewer.KanbanServer(self.board, 0)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(f"{base}/health") as r:
                health = json.loads(r.read().decode("utf-8"))
            self.assertIn(health["version"], ("5.0.0", "5.1.0", "5.2.0", "5.3.0", "5.4.0", "5.4.1", "5.5.0", "5.5.1", "5.5.2", "5.5.3", "5.5.4", "5.5.5", "5.5.6", "5.5.7", "5.5.8", "5.6.0", "5.6.1", "5.6.2", "5.6.3", "5.7.0", "5.7.4", "5.7.5", "5.7.6"))

            with urlopen(f"{base}/identity/kanban-system") as r:
                self.assertEqual(r.status, 200)
                page = r.read().decode("utf-8")
            self.assertIn("/assets/v500_identity.js", page)
            self.assertIn("/favicon.svg", page)
            self.assertIn("/assets/logo.svg", page)

            with urlopen(f"{base}/api/identity?project=kanban-system") as r:
                payload = json.loads(r.read().decode("utf-8"))
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["expressed"])
            self.assertIn("Local workshop craft.", payload["soul_md"])

            with self.assertRaises(HTTPError) as ctx:
                urlopen(f"{base}/api/identity?project=..%2Fescape")
            self.assertEqual(ctx.exception.code, 400)
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_07_hook_stdout_survives_cp1252_console(self):
        """Windows pipes default to cp1252: non-ASCII identity text must not crash the hook."""
        import os
        repo = self.base / "cp1252-repo"
        repo.mkdir()
        subprocess.run(["git", "init", str(repo)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@t.local"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Tester"], check=True)
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
        root_sha = subprocess.run(
            ["git", "-C", str(repo), "rev-list", "--max-parents=0", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        (self.board / "kanban-system" / ".project.json").write_text(
            json.dumps({"root_commit": root_sha}), encoding="utf-8"
        )
        soul = "Fact \u2192 Constraint \u2194 Next Move."
        kb_identity.identity_write(self.board, "kanban-system", files=[{"rel_path": "SOUL.md", "content": soul}])

        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        env.pop("PYTHONUTF8", None)
        proc = subprocess.run(
            [sys.executable, "-S", str(ROOT / "kb_identity_hook.py"), "--layer", "soul",
             "--board", str(self.board), "--harness", "cc"],
            input=json.dumps({"cwd": str(repo), "source": "compact", "hook_event_name": "SessionStart"}).encode("ascii"),
            capture_output=True, env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        proc.stdout.decode("ascii")  # pure ASCII on the wire
        out = json.loads(proc.stdout)
        self.assertIn(soul, out["hookSpecificOutput"]["additionalContext"])

        # Pluto: the unpatched ensure_ascii=False write really does crash on cp1252.
        bad = subprocess.run(
            [sys.executable, "-S", "-c",
             "import json,sys; sys.stdout.write(json.dumps({'t': '\\u2192'}, ensure_ascii=False))"],
            capture_output=True, env=env,
        )
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn(b"UnicodeEncodeError", bad.stderr)


if __name__ == "__main__":
    unittest.main()
