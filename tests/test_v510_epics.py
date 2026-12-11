#!/usr/bin/env python3
"""tests/test_v510_epics.py — Positive + Pluto Negative tests for KanbanBoard v5.1.0 First-Class Epics."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_epic
from scripts import wire_v510


class TestV510Epics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        (self.board / "kanban-system").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_inline_epic_creation_allows_any_slug_and_requires_concrete_summary(self):
        # Any valid slug (including 'core') is allowed — NO banned epic slugs!
        res = kb_epic.ensure_epic_ready_for_write(
            self.board,
            "kanban-system",
            "core",
            epic_summary="Deliver core ticket CRUD and state transitions",
            epic_body="## Scope\nTicket lifecycle primitives.",
        )
        self.assertTrue(res["created"])
        ep_md = self.board / "kanban-system" / "core" / "epic.md"
        self.assertTrue(ep_md.is_file())
        meta, body = kb_epic.split_frontmatter(ep_md.read_text(encoding="utf-8"))
        self.assertEqual(meta["state"], "active")
        self.assertEqual(meta["summary"], "Deliver core ticket CRUD and state transitions")
        self.assertIn("Ticket lifecycle primitives.", body)

        # Pluto negative: brand-new epic with missing or placeholder summary is rejected
        with self.assertRaises(ValueError):
            kb_epic.ensure_epic_ready_for_write(self.board, "kanban-system", "new-feature", epic_summary=None)
        with self.assertRaises(ValueError):
            kb_epic.ensure_epic_ready_for_write(self.board, "kanban-system", "new-feature", epic_summary="short")
        with self.assertRaises(ValueError):
            kb_epic.ensure_epic_ready_for_write(
                self.board, "kanban-system", "new-feature", epic_summary="Milestone for new-feature"
            )

    def test_02_epic_lifecycle_complete_blocks_writes_and_reopen_restores(self):
        kb_epic.ensure_epic_ready_for_write(
            self.board, "kanban-system", "epics-ui", epic_summary="Surface epics drawer and lifecycle controls"
        )
        # Seed 2 done tickets -> check complete_candidate
        ep_dir = self.board / "kanban-system" / "epics-ui"
        (ep_dir / "T001-drawer.md").write_text("---\nstatus: done\n---\n", encoding="utf-8")
        (ep_dir / "T002-api.md").write_text("---\nstatus: done\n---\n", encoding="utf-8")

        cand = kb_epic.check_epic_complete_candidate(self.board, "kanban-system", "epics-ui")
        self.assertIsNotNone(cand)
        self.assertEqual(cand["done_count"], 2)

        # Complete epic -> blocks both new ticket creation and rehome
        st = kb_epic.set_epic_state(self.board, "kanban-system", "epics-ui", "completed")
        self.assertEqual(st["state"], "completed")
        with self.assertRaises(PermissionError):
            kb_epic.ensure_epic_ready_for_write(self.board, "kanban-system", "epics-ui")
        with self.assertRaises(PermissionError):
            kb_epic.ensure_rehome_epic_allowed(self.board, "kanban-system", "epics-ui")

        # Reopen epic -> writes allowed again
        st2 = kb_epic.set_epic_state(self.board, "kanban-system", "epics-ui", "active")
        self.assertEqual(st2["state"], "active")
        ok = kb_epic.ensure_epic_ready_for_write(self.board, "kanban-system", "epics-ui")
        self.assertFalse(ok["created"])

    def test_03_rehome_ensures_epic_md_and_list_epics_skips_non_epic_dirs(self):
        # Non-epic directories (identity/, doc/) must never appear in list_epics
        (self.board / "kanban-system" / "identity").mkdir()
        (self.board / "kanban-system" / "identity" / "SOUL.md").write_text("soul", encoding="utf-8")
        (self.board / "kanban-system" / "doc").mkdir()

        # Rehome into a brand-new epic auto-creates valid epic.md
        kb_epic.ensure_rehome_epic_allowed(self.board, "kanban-system", "v510-polish")
        self.assertTrue((self.board / "kanban-system" / "v510-polish" / "epic.md").is_file())

        listed = kb_epic.list_epics(self.board, "kanban-system")
        slugs = [e["slug"] for e in listed["epics"]]
        self.assertEqual(slugs, ["v510-polish"])
        self.assertEqual(listed["active_count"], 1)
        self.assertEqual(listed["completed_count"], 0)

        # Pluto negative: invalid state and traversal rejected
        with self.assertRaises(ValueError):
            kb_epic.set_epic_state(self.board, "kanban-system", "v510-polish", "archived")
        with self.assertRaises(ValueError):
            kb_epic.list_epics(self.board, "../escape")

    def test_04_wire_v510_idempotency_against_live_99d2ecf_anchors_and_csp(self):
        sample_kb = (
            'import kb_version\n'
            'def api_create(ref: str, title: str, board: Path, pattern: str = "agile", plan: Optional[str] = None) -> dict:\n'
            '    proj_md = board / project / "project.md"\n'
            '    epic_md = board / project / epic / "epic.md"\n'
            '    if not proj_md.exists() or not epic_md.exists():\n'
            '        api_init(project, epic, board)\n'
        )
        k1 = wire_v510.patch_kb(sample_kb)
        self.assertEqual(k1, wire_v510.patch_kb(k1))
        self.assertIn("kb_epic.ensure_epic_ready_for_write", k1)

        sample_crud = "    dst_dir = board / target_proj / target_epic\n    dst_dir.mkdir(parents=True, exist_ok=True)\n"
        c1 = wire_v510.patch_kb_crud(sample_crud)
        self.assertEqual(c1, wire_v510.patch_kb_crud(c1))
        self.assertIn("kb_epic.ensure_rehome_epic_allowed", c1)

        sample_viewer = (
            'import kb_identity\n'
            'server_version = "KanbanViewer/5.0.0"\n'
            '        if path == "/api/case/reply":\n            pass\n'
            '        if path == "/api/identity":\n            pass\n'
        )
        v1 = wire_v510.patch_viewer(sample_viewer)
        self.assertEqual(v1, wire_v510.patch_viewer(v1))
        self.assertIn('"/api/epics"', v1)
        self.assertIn('"/api/epic/state"', v1)
        self.assertIn("KanbanViewer/5.1.0", v1)

        sample_shell = (
            '    const verBtn = document.getElementById("v42-topbar-ver");\n'
            '      if (verBtn) verBtn.classList.add("v42-hidden");\n'
            '        verBtn.classList.remove("v42-hidden");\n'
            '        <span class="v42-hide-mini">v5.0.0</span>\n'
            '      <button type="button" id="v42-topbar-ver" class="v42-ver-trigger v42-hidden"></button>\n'
        )
        s1 = wire_v510.patch_shell_js(sample_shell)
        self.assertEqual(s1, wire_v510.patch_shell_js(s1))
        self.assertIn('id="v42-epics-top-btn"', s1)
        self.assertIn("v5.1.0", s1)

        sample_skill = "# Kanban\n1. Orient\n"
        sk1 = wire_v510.patch_kanban_skill(sample_skill)
        self.assertEqual(sk1, wire_v510.patch_kanban_skill(sk1))
        self.assertIn("# Epics", sk1)

        # Strict CSP check on epics_drawer.js
        js = (ROOT / "resources" / "app" / "epics_drawer.js").read_text(encoding="utf-8")
        self.assertNotIn("style=", js)
        self.assertNotIn("alert(", js)

    def test_05_viewer_epic_routes_and_pluto_negatives(self):
        import viewer
        kb_epic.ensure_epic_ready_for_write(
            self.board,
            "kanban-system",
            "epics",
            epic_summary="First-class epic status and drawer lifecycle tracking.",
        )
        t_path = self.board / "kanban-system" / "epics" / "T001.md"
        t_path.write_text("---\ntitle: T1\nstatus: done\n---\n", encoding="utf-8")

        httpd = viewer.KanbanServer(self.board, 0)
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(f"{base}/api/epics?project=kanban-system") as r:
                epics_payload = json.loads(r.read().decode("utf-8"))
            self.assertTrue(epics_payload["ok"])
            self.assertEqual(len(epics_payload["epics"]), 1)
            self.assertEqual(epics_payload["epics"][0]["slug"], "epics")
            self.assertEqual(epics_payload["epics"][0]["state"], "active")

            def post_state(body: dict, csrf: str | None = httpd.csrf_token):
                headers = {"Content-Type": "application/json", "Origin": base}
                if csrf is not None:
                    headers["X-Kanban-CSRF"] = csrf
                req = Request(
                    f"{base}/api/epic/state",
                    data=json.dumps(body).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                return urlopen(req)

            # Complete + reopen happy path
            with post_state({"project": "kanban-system", "epic": "epics", "state": "completed", "reason": "All done"}) as r:
                done_res = json.loads(r.read().decode("utf-8"))
            self.assertEqual(done_res["state"], "completed")

            with post_state({"project": "kanban-system", "epic": "epics", "state": "active"}) as r:
                reopen_res = json.loads(r.read().decode("utf-8"))
            self.assertEqual(reopen_res["state"], "active")

            # Pluto negatives: missing CSRF -> 403, invalid state -> 400, path traversal -> 400
            with self.assertRaises(HTTPError) as ctx_csrf:
                post_state({"project": "kanban-system", "epic": "epics", "state": "completed"}, csrf=None)
            self.assertEqual(ctx_csrf.exception.code, 403)

            with self.assertRaises(HTTPError) as ctx_state:
                post_state({"project": "kanban-system", "epic": "epics", "state": "deleted"})
            self.assertEqual(ctx_state.exception.code, 400)

            with self.assertRaises(HTTPError) as ctx_trav:
                post_state({"project": "kanban-system", "epic": "../escape", "state": "completed"})
            self.assertEqual(ctx_trav.exception.code, 400)
        finally:
            httpd.server_close()

    def test_06_mcp_ticket_and_project_epic_surfaces(self):
        import mcp_server

        ticket_tool = next(t for t in mcp_server.TOOLS if t["name"] == "kanban_ticket")
        props = ticket_tool["inputSchema"]["properties"]
        self.assertIn("epic_summary", props)
        self.assertIn("epic_body", props)

        proj_tool = next(t for t in mcp_server.TOOLS if t["name"] == "kanban_project")
        proj_props = proj_tool["inputSchema"]["properties"]
        self.assertIn("epic", proj_props)
        self.assertIn("epic_complete", proj_props["action"]["enum"])
        self.assertIn("epic_reopen", proj_props["action"]["enum"])

        doc_tool = next(t for t in mcp_server.TOOLS if t["name"] == "kanban_doc")
        self.assertEqual(doc_tool["inputSchema"]["properties"]["epic"]["description"], "Optional epic slug")

        captured: list[dict] = []

        def call_mcp_raw(name: str, args: dict) -> str:
            captured.clear()
            with patch.object(mcp_server, "send_response", side_effect=captured.append):
                mcp_server.handle_tool_call(1, name, args, self.board, mode="work")
            self.assertEqual(len(captured), 1)
            res = captured[0]["result"]
            self.assertFalse(res.get("isError", False), res)
            return res["content"][0]["text"]

        def call_mcp(name: str, args: dict) -> dict:
            return json.loads(call_mcp_raw(name, args))

        r_create_text = call_mcp_raw(
            "kanban_ticket",
            {
                "action": "create",
                "project": "kanban-system",
                "epic": "mcp-epic",
                "title": "Verify MCP epic creation",
                "epic_summary": "Auto-initialized epic from MCP ticket create flow.",
                "epic_body": "Details on the MCP epic scope.",
            },
        )
        self.assertIn("T001", r_create_text)
        self.assertTrue((self.board / "kanban-system" / "mcp-epic" / "epic.md").is_file())

        # Close ticket -> epic_complete -> epic_reopen via kanban_project
        t_file = self.board / "kanban-system" / "mcp-epic" / "T001.md"
        t_file.write_text(t_file.read_text(encoding="utf-8").replace("status: backlog", "status: done"), encoding="utf-8")

        r_list = call_mcp("kanban_project", {"action": "epic_list", "project": "kanban-system"})
        self.assertTrue(r_list["ok"])
        self.assertEqual(len(r_list["epics"]), 1)

        r_comp = call_mcp(
            "kanban_project",
            {"action": "epic_complete", "project": "kanban-system", "epic": "mcp-epic", "reason": "Verified"},
        )
        self.assertEqual(r_comp["state"], "completed")

        r_reopen = call_mcp(
            "kanban_project",
            {"action": "epic_reopen", "project": "kanban-system", "epic": "mcp-epic"},
        )
        self.assertEqual(r_reopen["state"], "active")

    def test_07_guard_timeout_fixes_and_claude_deny(self):
        from scripts import install_qa_lock

        root_hooks = json.loads((ROOT / "hooks.json").read_text(encoding="utf-8"))
        agy_str = json.dumps(root_hooks)
        self.assertIn(" -S ", agy_str)
        self.assertNotIn("call_mcp_tool", agy_str)

        cc_hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn(" -S ", json.dumps(cc_hooks))

        guard_path = str(ROOT / "hooks" / "guard.py")
        # Benign Claude Read -> exit 0
        ok_proc = subprocess.run(
            [sys.executable, "-S", guard_path, "--client", "claude"],
            input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(ROOT / "README.md")}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)

        # Blocked Claude Read on .qa_secret -> exit 2
        blk_proc = subprocess.run(
            [sys.executable, "-S", guard_path, "--client", "claude"],
            input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": "C:/Users/demo/.kanban/.qa_secret"}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(blk_proc.returncode, 2)

        # Blocked Antigravity write_file (Path) & write_to_file (TargetFile) on board ticket -> exit 0 + decision="deny"
        agy_blk = subprocess.run(
            [sys.executable, "-S", guard_path, "--client", "antigravity"],
            input=json.dumps({"toolCall": {"name": "write_file", "args": {"Path": str(ROOT / "board" / "p" / "e" / "T001.md")}}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(agy_blk.returncode, 0)
        self.assertEqual(json.loads(agy_blk.stdout)["decision"], "deny")

        agy_blk2 = subprocess.run(
            [sys.executable, "-S", guard_path, "--client", "antigravity"],
            input=json.dumps({"toolCall": {"name": "write_to_file", "args": {"TargetFile": str(ROOT / "board" / "p" / "e" / "T001.md")}}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(agy_blk2.returncode, 0)
        self.assertEqual(json.loads(agy_blk2.stdout)["decision"], "deny")

        agy_ok = subprocess.run(
            [sys.executable, "-S", guard_path, "--client", "antigravity"],
            input=json.dumps({"toolCall": {"name": "write_file", "args": {"Path": str(ROOT / "README.md")}}}),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(agy_ok.returncode, 0)
        self.assertEqual(json.loads(agy_ok.stdout)["decision"], "allow")

        # Installer installs Claude permissions.deny & removes duplicate AGY hook when plugin hooks.json exists
        with tempfile.TemporaryDirectory() as td:
            fake_home = Path(td)
            claude_dir = fake_home / ".claude"
            claude_dir.mkdir(parents=True)
            (claude_dir / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Read(*)"]}}), encoding="utf-8")

            gemini_cfg = fake_home / ".gemini" / "config"
            (gemini_cfg / "plugins" / "kanban-board").mkdir(parents=True)
            (gemini_cfg / "plugins" / "kanban-board" / "hooks.json").write_text("{}", encoding="utf-8")
            (gemini_cfg / "hooks.json").write_text(json.dumps({"kanban-qa-guard": {"enabled": True}, "other": {}}), encoding="utf-8")

            with patch.object(Path, "home", return_value=fake_home):
                install_qa_lock.install_claude_permissions_deny()
                install_qa_lock.install_antigravity_hook()

            saved_cc = json.loads((claude_dir / "settings.json").read_text(encoding="utf-8"))
            self.assertEqual(saved_cc["permissions"]["allow"], ["Read(*)", "mcp__plugin_kanban-board_kanban__kanban_qa", "mcp__plugin_kanban-board_kanban__kanban_doc"])
            for rule in install_qa_lock.CLAUDE_DENY_RULES:
                self.assertIn(rule, saved_cc["permissions"]["deny"])

            saved_agy = json.loads((gemini_cfg / "hooks.json").read_text(encoding="utf-8"))
            self.assertNotIn("kanban-qa-guard", saved_agy)
            self.assertIn("other", saved_agy)


if __name__ == "__main__":
    unittest.main()
