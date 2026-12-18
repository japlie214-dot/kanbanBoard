#!/usr/bin/env python3
"""tests/test_v520_logs_diagram_export_and_cases.py — Positive + Pluto Negative + Integration E2E tests for v5.2.0."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_cases
import kb_doc_export
import kb_doc_store
import kb_logs
import kb_stack_diagram
import mcp_server
import viewer
from scripts import wire_v520


class TestV520Suite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        self.board.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_wide_event_logging_redaction_monotonic_seq_and_7day_pruning(self):
        now = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)
        log_dir = kb_logs.logs_root(self.board)
        log_dir.mkdir(parents=True)
        old_file = log_dir / "2026-11-20.jsonl"
        recent_file = log_dir / "2026-11-30.jsonl"
        old_file.write_text('{"ts":"2026-11-20T00:00:00Z","seq":1}\n', encoding="utf-8")
        recent_file.write_text(
            '{"ts":"2026-11-30T00:00:00Z","seq":2,"level":"info","source":"mcp","event":"ping","ok":true}\n',
            encoding="utf-8",
        )

        tr = kb_logs.new_trace_id("doc")
        rec1 = kb_logs.emit_event(
            self.board,
            source="mcp",
            event="kanban_project.bump_version",
            ok=True,
            duration_ms=14.6,
            actor="builder",
            project="kanban-system",
            ref="kanban-system/core/T001",
            trace_id=tr,
            summary="Bumped version to V5.2.0 and enqueued TELL job",
            detail={"csrf_token": "super-secret", "qa_passkey": "otp-99", "api_key": "sk-123", "long_blob": "a" * 900},
            now=now,
        )
        rec2 = kb_logs.emit_event(
            self.board,
            source="doc",
            event="doc.tell.done",
            ok=True,
            project="kanban-system",
            trace_id=tr,
            summary="TELL completed",
            now=now,
        )
        # Monotonic seq prevents dropping same-millisecond events in after_seq queries
        self.assertGreater(rec2["seq"], rec1["seq"])
        after = kb_logs.query_logs(self.board, after_seq=rec1["seq"])
        self.assertEqual([e["event"] for e in after["events"]], ["doc.tell.done"])

        # Secret redaction & string cap
        self.assertEqual(rec1["detail"]["csrf_token"], "[REDACTED]")
        self.assertEqual(rec1["detail"]["qa_passkey"], "[REDACTED]")
        self.assertEqual(rec1["detail"]["api_key"], "[REDACTED]")
        self.assertLessEqual(len(rec1["detail"]["long_blob"]), kb_logs.MAX_DETAIL_STR_CHARS)
        # 7-day auto-prune deleted 2026-11-20.jsonl and preserved 2026-11-30.jsonl
        self.assertFalse(old_file.exists())
        self.assertTrue(recent_file.exists())

        res = kb_logs.query_logs(self.board, source="mcp", trace_id=tr)
        self.assertEqual(len(res["events"]), 1)
        digest = kb_logs.format_llm_digest(res["events"])
        self.assertIn("kanban_project.bump_version", digest)
        self.assertNotIn("super-secret", digest)
        self.assertNotIn("otp-99", digest)

    def test_02_stack_diagram_fixes_overflow_overlapping_pills_and_icons(self):
        spec = {
            "title": "Artifact Relay Assembly & Verification Flow",
            "groups": [
                {
                    "label": "SOURCE INPUTS",
                    "nodes": [
                        {"id": "starter", "label": "starter.html", "subtitle": "Base HTML shell with splice markers"},
                        {"id": "app", "label": "app.html", "subtitle": "DOM controls & 19 element IDs"},
                        {"id": "css", "label": "game.css", "subtitle": "Yard & HUD styles"},
                        {"id": "js", "label": "game.js", "subtitle": "Simulation & window.REMOTE_ACTIONS"},
                    ],
                },
                {
                    "label": "RELAY BUNDLER",
                    "nodes": [
                        {"id": "build", "label": "build.mjs", "subtitle": "Marker-splicing assembler"},
                    ],
                },
                {
                    "label": "BUNDLED OUTPUT & GATE",
                    "nodes": [
                        {"id": "farm", "label": "farm.html", "subtitle": "Self-contained Henhouse bundle"},
                        {"id": "verify", "label": "verify.mjs", "subtitle": "Marker, ID & title smoke gate"},
                    ],
                },
            ],
            "edges": [
                {"from": "starter", "to": "build", "label": "template"},
                {"from": "app", "to": "build", "label": "markup"},
                {"from": "css", "to": "build", "label": "styles"},
                {"from": "js", "to": "build", "label": "inlined logic"},
                {"from": "build", "to": "farm", "label": "emits"},
                {"from": "build", "to": "verify", "label": "asserts 19 IDs", "dashed": True},
            ],
        }
        self.assertEqual(kb_stack_diagram.infer_icon_key({"label": "starter.html"}), "html")
        self.assertEqual(kb_stack_diagram.infer_icon_key({"label": "game.css"}), "css")
        self.assertEqual(kb_stack_diagram.infer_icon_key({"label": "game.js"}), "js")
        self.assertEqual(kb_stack_diagram.infer_icon_key({"label": "build.mjs"}), "bundle")
        self.assertEqual(kb_stack_diagram.infer_icon_key({"label": "verify.mjs"}), "test")

        svg = kb_stack_diagram.render_stack_diagram_svg(spec, board=self.board, theme="light")
        last_path_idx = svg.rfind('marker-end="url(#kb-arrow)"')
        first_pill_idx = svg.find('class="kb-edge-pill"')
        self.assertGreater(last_path_idx, 0)
        self.assertGreater(first_pill_idx, last_path_idx)

        g0 = sorted(
            int(m.group(2))
            for m in re.finditer(r'class="kb-edge-pill"><rect x="(\d+)" y="(\d+)"', svg)
            if int(m.group(1)) < 500
        )
        self.assertEqual(len(g0), 4)
        for a, b in zip(g0, g0[1:]):
            self.assertGreaterEqual(b - a, 20, f"Overlapping pills in gutter 0: {g0}")

        # Verify zero vertical edge trunks cross inside any pill horizontal bounds and emits sits above asserts
        pills = [
            (int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4))
            for m in re.finditer(
                r'class="kb-edge-pill"><rect x="(\d+)" y="(\d+)" width="(\d+)"[^>]*><text[^>]*>([^<]+)</text>',
                svg,
            )
        ]
        pill_by_lbl = {lbl: (px, py, pw) for px, py, pw, lbl in pills}
        self.assertLess(pill_by_lbl["emits"][1], pill_by_lbl["asserts 19 IDs"][1])
        for pm in re.finditer(r'd="M \d+ (\d+) H (\d+) V (\d+) H \d+"', svg):
            y1, mx, y2 = int(pm.group(1)), int(pm.group(2)), int(pm.group(3))
            if y1 == y2:
                continue
            ymin, ymax = min(y1, y2), max(y1, y2)
            for px, py, pw, lbl in pills:
                if py <= ymax and (py + 20) >= ymin:
                    self.assertFalse(
                        px <= mx <= px + pw,
                        f"Trunk x={mx} intersects pill {lbl!r} [{px}..{px + pw}]",
                    )

        # Fragment wrapper maintains .sd-frame dark/light CSS variables compatibility & ValueError negative
        frag = kb_stack_diagram.render_stack_diagram_fragment(spec, board=self.board)
        self.assertIn('class="sd-frame"', frag)
        self.assertIn('data-sd-theme="light"', frag)
        with self.assertRaises(ValueError):
            kb_stack_diagram.render_stack_diagram_svg({"title": "Empty", "groups": []})

    def test_03_live_cases_c1000_sort_and_prefix_collision_on_real_module(self):
        proj = self.board / "demo" / "core"
        proj.mkdir(parents=True)
        (self.board / "demo" / "project.md").write_text("# Demo\n", encoding="utf-8")
        (proj / "epic.md").write_text("# Core\n", encoding="utf-8")
        (proj / "T001.md").write_text("---\ntitle: T1\nstatus: backlog\nsince: 2026-01-01\n---\n\n## Outcome\nOk\n", encoding="utf-8")

        cdir = kb_cases.cases_root(self.board)
        cdir.mkdir(parents=True)
        for cid, title in (("C100", "Hundredth Case"), ("C999", "Nine Hundred Ninety Nine"), ("C1000", "Thousandth Case")):
            (cdir / f"{cid}-sample.md").write_text(
                f"---\nid: {cid}\ntitle: {title}\nkind: qa\nauthor: qa\nupdated_at: 2026-12-01T00:00:00Z\ntickets:\n  - demo/core/T001\nprojects:\n  - demo\nepics:\n  - demo/core\n---\n\nBody {cid}\n",
                encoding="utf-8",
            )

        listed = kb_cases.api_case_list(self.board)
        self.assertEqual([i["id"] for i in listed["items"]], ["C1000", "C999", "C100"])
        # Pluto Negative: fetching C100 must NOT match C1000-sample.md!
        c100 = kb_cases.api_case_show("C100", self.board)
        self.assertEqual(c100["id"], "C100")
        c1000 = kb_cases.api_case_show("C1000", self.board)
        self.assertEqual(c1000["id"], "C1000")

    def test_04_wire_v520_export_cleanups_logo_and_csp(self):
        c1 = wire_v520.patch_kb_cases(
            'def _next_case_id(board):\n    pass\n'
            'rows = sorted(cdir.glob("C*.md"), reverse=True)\n'
            'hits = sorted(cdir.glob(f"{cid}*.md"))\n'
        )
        self.assertEqual(c1, wire_v520.patch_kb_cases(c1))
        self.assertIn("key=_case_num_key, reverse=True", c1)
        self.assertIn('cdir.glob(f"{cid}-*.md")', c1)

        # Real kb_doc_export output check
        (self.board / "alpha" / "core").mkdir(parents=True)
        (self.board / "alpha" / "project.md").write_text("# Alpha\n", encoding="utf-8")
        kb_doc_store.upsert_section(
            self.board, "alpha", "arch", title="Architecture", tell_html="<p>Hello</p>", version="V1.0.0", source_tickets=["alpha/core/T001"]
        )
        html_out = kb_doc_export.build_formal_tell_print_html(self.board, "alpha")
        self.assertIn('<div class="cover-kicker">DOCUMENTATION</div>', html_out)
        self.assertIn("Technical specification and architecture reference", html_out)
        self.assertNotIn("Source tickets", html_out)

        # Strict CSP & App hooks on live logs_view.js & shell.js
        logs_js = (ROOT / "resources" / "app" / "logs_view.js").read_text(encoding="utf-8")
        shell_js = (ROOT / "resources" / "app" / "shell.js").read_text(encoding="utf-8")
        self.assertNotIn("style=", logs_js)
        self.assertNotIn("alert(", logs_js)
        self.assertIn("App.renderLogsView", logs_js)
        self.assertIn("App.stopLogsPoll", logs_js)
        self.assertIn('/assets/logo.svg', shell_js)
        self.assertRegex(shell_js, r"v5\.[23456]\.[0-8]|v5\.7\.[0123456]")
        self.assertEqual(wire_v520.main(["--check"]), 0)

    def test_05_real_http_logs_api_sse_and_mcp_logs_view(self):
        proj = self.board / "alpha" / "core"
        proj.mkdir(parents=True)
        (self.board / "alpha" / "project.md").write_text("# Alpha\n", encoding="utf-8")
        (proj / "epic.md").write_text("# Core\n", encoding="utf-8")
        (proj / "T001.md").write_text("---\ntitle: Seed\nstatus: backlog\nsince: 2026-01-01\n---\n\n## Outcome\nSeed\n", encoding="utf-8")

        # Exercise real MCP handle_tool_call emit + view="logs"
        captured = []
        orig_send = mcp_server.send_response
        mcp_server.send_response = lambda obj: captured.append(obj)
        try:
            mcp_server.handle_tool_call(1, "kanban_board", {"view": "overview", "project": "alpha"}, self.board, mode="work")
            mcp_server.handle_tool_call(2, "kanban_board", {"view": "logs", "source": "mcp", "limit": 10}, self.board, mode="qa")
        finally:
            mcp_server.send_response = orig_send

        logs_payload = json.loads(captured[1]["result"]["content"][0]["text"])
        self.assertTrue(logs_payload["ok"])
        self.assertGreaterEqual(len(logs_payload["events"]), 1)
        self.assertIn("llm_digest", logs_payload)

        # Exercise real Viewer HTTP routes + CSRF + /api/logs + SSE /api/logs/stream
        httpd = viewer.KanbanServer(self.board, 0)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(f"{base}/health") as r:
                health = json.loads(r.read().decode("utf-8"))
            self.assertIn(health["version"], ("5.2.0", "5.3.0", "5.4.0", "5.4.1", "5.5.0", "5.5.1", "5.5.2", "5.5.3", "5.5.4", "5.5.5", "5.5.6", "5.5.7", "5.5.8", "5.6.0", "5.6.1", "5.6.2", "5.6.3", "5.7.0", "5.7.1", "5.7.2", "5.7.3", "5.7.4", "5.7.5", "5.7.6"))

            with urlopen(f"{base}/assets/v520_logs.css") as r:
                self.assertEqual(r.status, 200)

            # Negative: bad CSRF rejected & logged as viewer warn event
            bad_req = Request(
                f"{base}/api/doc/queue/retry",
                data=json.dumps({"job_id": "job-missing"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Origin": base, "X-Kanban-CSRF": "wrong"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as ctx:
                urlopen(bad_req)
            self.assertEqual(ctx.exception.code, 403)

            with urlopen(f"{base}/api/logs?source=viewer&level=warn") as r:
                vlogs = json.loads(r.read().decode("utf-8"))
            self.assertGreaterEqual(len(vlogs["events"]), 1)

            # Positive: SSE stream delivers events matching after_seq=0 and disconnects cleanly
            with urlopen(f"{base}/api/logs/stream?after_seq=0", timeout=5) as r:
                self.assertIn("text/event-stream", r.headers.get("Content-Type", ""))
                first_chunk = b""
                while b"\n\n" not in first_chunk:
                    part = r.read1(1024)
                    if not part:
                        break
                    first_chunk += part
            self.assertIn(b"data: {", first_chunk)
        finally:
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
