#!/usr/bin/env python3
"""tests/test_v530_show_feedback_and_autoreload.py — Positive + Pluto Negative + Integration E2E tests for v5.3.0."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_doc_runner
import kb_doc_store
import kb_doc_v401
import viewer
from scripts import wire_v530


class TestV530ShowAndFeedback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        self.board.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_cinema_engine_v2_and_v1_compat_plus_csp(self):
        ce = (ROOT / "doc_shared" / "cinema-engine.js").read_text(encoding="utf-8")
        for sym in (
            "withCamera", "springMove", "createRNG", "boilOffset", "drawSocket",
            "drawKeyPiece", "drawSafeHud", "destroy()", "createCinemaStage",
            "drawCallout", "ditherRect", "mount",
        ):
            self.assertIn(sym, ce)
        self.assertNotIn("Math.random()", ce)
        self.assertNotIn("Date.now()", ce)
        self.assertNotIn("style=", ce)
        self.assertNotIn("alert(", ce)

        for fname in ("shell.js", "v530_doc_enhancer.js"):
            js = (ROOT / "doc_shared" / fname).read_text(encoding="utf-8")
            self.assertNotIn("style=", js, f"Inline style= found in doc_shared/{fname}")
            self.assertNotIn("alert(", js, f"alert( found in doc_shared/{fname}")

        enh = (ROOT / "doc_shared" / "v530_doc_enhancer.js").read_text(encoding="utf-8")
        self.assertIn("kb-bottom-actions", enh)
        self.assertIn("v53-fb-target", enh)
        self.assertIn("&bust=", enh)

        sh = (ROOT / "doc_shared" / "shell.js").read_text(encoding="utf-8")
        self.assertIn("kb-bottom-actions", sh)
        self.assertIn("v53-fb-target", sh)
        self.assertIn("&bust=", sh)

        guide = (ROOT / "doc_prompts" / "SHOW-GUIDE.md").read_text(encoding="utf-8")
        self.assertIn("export function mountShow", guide)
        self.assertIn("engine.drawSafeHud", guide)
        self.assertIn("full HTML5 Canvas 2D", guide)

    def test_02_targeted_feedback_filtering_source_tickets_merge_and_prompts(self):
        (self.board / "alpha" / "core").mkdir(parents=True)
        (self.board / "alpha" / "project.md").write_text("# Alpha\n", encoding="utf-8")
        (self.board / "alpha" / "core" / "epic.md").write_text("---\nstatus: active\nsummary: Core.\n---\n", encoding="utf-8")

        # source_tickets merges across consecutive upsert_section calls instead of overwriting
        kb_doc_store.upsert_section(
            self.board, "alpha", "core",
            title="Core Engine", tell_html="<p>V1</p>", version="V1.0.0",
            source_tickets=["alpha/core/T001"],
        )
        kb_doc_store.upsert_section(
            self.board, "alpha", "core",
            title="Core Engine", tell_html="<p>V2</p>", show_js="export function mountShow() {}", version="V1.1.0",
            source_tickets=["alpha/core/T002"],
        )
        sec = kb_doc_store.read_section(self.board, "alpha", "core")
        self.assertEqual(sec["meta"]["source_tickets"], ["alpha/core/T001", "alpha/core/T002"])

        # Legacy untargeted feedback file line must default to target='tell'
        fb_file = self.board / "alpha" / "doc" / "feedback.jsonl"
        fb_file.write_text(
            json.dumps({
                "id": "fb-legacy", "section": "core", "author": "Boss",
                "text": "Legacy tell feedback", "status": "open", "created_at": "2026-12-01T00:00:00Z",
            }) + "\n",
            encoding="utf-8",
        )
        kb_doc_store.add_feedback(self.board, "alpha", "Fix SHOW star notch size", section="core", target="show")
        kb_doc_store.add_feedback(self.board, "alpha", "Clarify TELL retry table", section="core", target="tell")
        # Pluto negative: unknown target defaults safely to tell instead of polluting show
        fb_weird = kb_doc_store.add_feedback(self.board, "alpha", "Invalid target check", section="core", target="bogus")
        self.assertEqual(fb_weird["target"], "tell")

        tell_fb = kb_doc_store.list_feedback(self.board, "alpha", status="open", target="tell")
        show_fb = kb_doc_store.list_feedback(self.board, "alpha", status="open", target="show")
        self.assertEqual([f["text"] for f in show_fb], ["Fix SHOW star notch size"])
        self.assertEqual(len(tell_fb), 3)

        # Prompt builders honor strict target isolation
        tell_prompt = kb_doc_runner.build_tell_prompt(self.board, "alpha", "V1.1.0", ["alpha/core/T002"])
        self.assertIn("Clarify TELL retry table", tell_prompt)
        self.assertNotIn("Fix SHOW star notch size", tell_prompt)

        show_ctx = kb_doc_v401.build_show_context_v401(self.board, "alpha", "core")
        self.assertEqual([f["text"] for f in show_ctx["open_boss_feedback"]], ["Fix SHOW star notch size"])
        show_prompt = kb_doc_runner.build_show_prompt(self.board, "alpha", "core")
        self.assertIn("export function mountShow", show_prompt)
        self.assertIn("Fix SHOW star notch size", show_prompt)
        self.assertNotIn("Clarify TELL retry table", show_prompt)

    def test_03_wire_v530_idempotency_and_live_http_routes(self):
        sample_store = (
            'meta["source_tickets"] = list(dict.fromkeys(str(t) for t in source_tickets))\n'
            'def list_feedback(board: Path, project: str, status: Optional[str] = None) -> list[dict[str, Any]]:\n'
            '    items = []\n'
            '    return items\n'
            'def add_feedback(board, project, slug, text, author: str = "Boss",):\n'
            '    item = {"status": "open",}\n'
        )
        s1 = wire_v530.patch_kb_doc_store(sample_store)
        self.assertEqual(s1, wire_v530.patch_kb_doc_store(s1))
        self.assertIn('list(meta.get("source_tickets") or [])', s1)
        self.assertIn('target: Optional[str] = None', s1)

        sample_tpl = "<html><head></head><body></body></html>"
        t1 = wire_v530.patch_starter_template(sample_tpl)
        self.assertEqual(t1, wire_v530.patch_starter_template(t1))
        self.assertIn("v530_doc.css", t1)
        self.assertIn("v530_doc_enhancer.js", t1)

        self.assertEqual(wire_v530.main(["--check"]), 0)

        # Real HTTP integration test: /health 5.3.0, assets, POST /api/doc/feedback target='show', /api/doc/show.js no-store
        (self.board / "demo" / "core").mkdir(parents=True)
        (self.board / "demo" / "project.md").write_text("# Demo\n", encoding="utf-8")
        kb_doc_store.upsert_section(
            self.board, "demo", "core",
            title="Core", tell_html="<p>Hi</p>",
            show_js="export function mountShow(c, engine) { return engine.mount(c, { duration: 4, render() {} }); }",
            version="V1.0.0",
        )
        httpd = viewer.KanbanServer(self.board, 0)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(f"{base}/health") as r:
                self.assertIn(json.loads(r.read().decode("utf-8"))["version"], ("5.3.0", "5.4.0", "5.4.1", "5.5.0", "5.5.1", "5.5.2", "5.5.3", "5.5.4", "5.5.5", "5.5.6", "5.5.7", "5.5.8", "5.6.0", "5.6.1", "5.6.2", "5.6.3", "5.7.0", "5.7.4", "5.7.5", "5.7.6"))
            for asset in ("/doc-shared/v530_doc.css", "/doc-shared/v530_doc_enhancer.js", "/doc_shared/v530_doc.css", "/doc_shared/v530_doc_enhancer.js"):
                with urlopen(base + asset) as r:
                    self.assertEqual(r.status, 200)
            with urlopen(f"{base}/api/doc/show.js?project=demo&slug=core&bust=123") as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.headers.get("Cache-Control"), "no-store")
            req = Request(
                f"{base}/api/doc/feedback",
                data=json.dumps({"project": "demo", "section": "core", "text": "Zoom closer on socket", "target": "show"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Origin": base, "X-Kanban-CSRF": httpd.csrf_token},
                method="POST",
            )
            with urlopen(req) as r:
                fb_res = json.loads(r.read().decode("utf-8"))
            self.assertEqual(fb_res["feedback"]["target"], "show")
        finally:
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
