#!/usr/bin/env python3
"""tests/test_v540_constraint_chain_and_tts.py — Positive + Pluto Negative + Integration E2E tests for v5.4.0."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_cases
import kb_doc_constraints
import kb_doc_runner
import kb_doc_store
import kb_doc_tts
import viewer
from scripts import wire_v540


class TestV540ConstraintChainAndTTS(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        self.board.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_constraint_evidence_collection_sorting_and_isolation(self):
        ep_dir = self.board / "alpha" / "core"
        ep_dir.mkdir(parents=True)
        (self.board / "alpha" / "project.md").write_text("# Alpha\n", encoding="utf-8")
        (ep_dir / "epic.md").write_text("---\nstatus: active\n---\nEnforce shape-matched certification sockets.\n", encoding="utf-8")
        (ep_dir / "T1-first.md").write_text(
            "---\nid: T1\ntitle: Add socket check\nstatus: done\n---\n## Outcome\nReject square keys at star sockets.\n## Prove\nUnit test fails on square key.\n",
            encoding="utf-8",
        )
        # Ensure T1 does not falsely match T10
        (ep_dir / "T10-later.md").write_text(
            "---\nid: T10\ntitle: Unrelated task\nstatus: backlog\n---\n## Outcome\nUnrelated.\n",
            encoding="utf-8",
        )

        cdir = self.board / "_cases"
        cdir.mkdir()
        (cdir / "C999.md").write_text(
            "---\nid: C999\nkind: discovery\nproject: alpha\nepic: core\nstatus: active\ntitle: Old note\n---\nOlder observation.\n",
            encoding="utf-8",
        )
        (cdir / "C1000.md").write_text(
            "---\nid: C1000\nkind: qa_reject\nverdict: fail\nproject: alpha\nepic: core\ntickets: [alpha/core/T1]\nstatus: active\ntitle: Square key leaked past audit\n---\nqa_reject because unvalidated stamp passed without star lock.\n",
            encoding="utf-8",
        )
        # Pluto negatives: archived case + other project case must never bleed in
        (cdir / "C1001.md").write_text(
            "---\nid: C1001\nkind: qa_reject\nproject: alpha\ntickets: [alpha/core/T1]\nstatus: archived\ntitle: Archived noise\n---\nIgnore.\n",
            encoding="utf-8",
        )
        (cdir / "C1002.md").write_text(
            "---\nid: C1002\nkind: fail\nproject: beta\nstatus: active\ntitle: Beta secret\n---\nWrong project.\n",
            encoding="utf-8",
        )

        ev = kb_doc_constraints.build_constraint_evidence(self.board, "alpha", ["alpha/core/T1"])
        self.assertEqual([t["title"] for t in ev["tickets"]], ["Add socket check"])
        self.assertIn("shape-matched", ev["tickets"][0]["epic_intent"])
        self.assertEqual([c["id"] for c in ev["cases"]], ["C1000", "C999"])
        self.assertTrue(any("qa_reject" in t for t in ev["key_constraints"]))

        # Unmocked real kb_cases.api_case_create schema (projects: [...], epics: [...], kind: qa|bug|discovery)
        (self.board / "beta" / "sim").mkdir(parents=True)
        (self.board / "beta" / "project.md").write_text("# Beta\n", encoding="utf-8")
        (self.board / "beta" / "sim" / "epic.md").write_text("---\nstatus: active\n---\nSim.\n", encoding="utf-8")
        (self.board / "beta" / "sim" / "T001.md").write_text(
            "---\ntitle: Sim loop\nstatus: done\n---\n## Outcome\nRun.\n## Prove\nPass.\n",
            encoding="utf-8",
        )
        c_disc = kb_cases.api_case_create(
            "Sim note", ["beta/sim/T001"], "Early note", self.board, kind="discovery"
        )
        c_qa = kb_cases.api_case_create(
            "QA verdict: FAIL traversal leak", ["beta/sim/T001"], "P1 blocker FAIL on traversal.", self.board, kind="qa"
        )
        c_old = kb_cases.api_case_create(
            "Old bug archived", ["beta/sim/T001"], "Archived bug.", self.board, kind="bug"
        )
        kb_cases.archive_stale_cases(self.board)  # active fresh cases stay under _cases/
        arch = self.board / "_cases" / "_archived"
        arch.mkdir(exist_ok=True)
        Path(c_old["path"]).rename(arch / Path(c_old["path"]).name)

        real_ev = kb_doc_constraints.build_constraint_evidence(self.board, "beta", ["beta/sim/T001"])
        real_ids = [c["id"] for c in real_ev["cases"]]
        self.assertIn(c_qa["id"], real_ids)
        self.assertIn(c_disc["id"], real_ids)
        self.assertNotIn(c_old["id"], real_ids)
        self.assertEqual(real_ids[0], c_qa["id"], "Failing QA case should outrank discovery case")

    def test_02_tts_fallback_audio_path_traversal_and_wav_resolution(self):
        (self.board / "alpha" / "doc" / "sections" / "core").mkdir(parents=True)
        prep = kb_doc_tts.ensure_pocket_tts(self.board, auto_install=False)
        self.assertFalse(prep["ok"])
        self.assertEqual(prep["engine"], "speechSynthesis-fallback")

        # Verify beat index preservation when beat 0 has no narration text
        res = kb_doc_tts.synthesize_show_audio(
            self.board, "alpha", "core",
            [
                {"label": "Silent intro"},
                {"but": "Naive check breaks", "so": "Socket rejects bad key", "narration": "A naive checkmark fails until the star socket rejects invalid tokens."},
            ],
            enabled=True, auto_install=False,
        )
        self.assertEqual(res["engine"], "speechSynthesis-fallback")
        self.assertEqual(res["beats"][0]["index"], 1)

        # Config validation supports TTS knobs cleanly
        patched_cfg = kb_doc_store.validate_config_patch({"tts_enabled": False, "tts_auto_install": True, "tts_voice": "marius"})
        self.assertEqual(patched_cfg, {"tts_enabled": False, "tts_auto_install": True, "tts_voice": "marius"})
        with self.assertRaises(ValueError):
            kb_doc_store.validate_config_patch({"tts_voice": "../bad"})

        manifest_path = kb_doc_tts.resolve_audio_file(self.board, "alpha", "core", "manifest.json")
        self.assertIsNotNone(manifest_path)

        # Write a synthetic wav and verify strict whitelist resolution (no filename/project/slug traversal)
        wav_path = self.board / "alpha" / "doc" / "sections" / "core" / "audio" / "beat-01.wav"
        kb_doc_tts.write_silent_wav(wav_path, duration_s=0.1)
        self.assertEqual(kb_doc_tts.resolve_audio_file(self.board, "alpha", "core", "beat-01.wav"), wav_path.resolve())
        for bad in ("../meta.json", "..\\..\\meta.json", "shell.py", "_beats_input.json", "beat-1.wav"):
            self.assertIsNone(kb_doc_tts.resolve_audio_file(self.board, "alpha", "core", bad))
        for bad_proj, bad_slug in (("../outside", "core"), ("alpha", "../../secret"), ("a/b", "core"), ("alpha", "bad_SLug!")):
            with self.assertRaises(ValueError):
                kb_doc_tts.resolve_audio_file(self.board, bad_proj, bad_slug, "manifest.json")

    def test_03_cinema_engine_v21_and_tooltip_cleanup(self):
        ce = (ROOT / "doc_shared" / "cinema-engine.js").read_text(encoding="utf-8")
        for sym in ("drawSafeHud", "BUT · ", "SO · ", "b.term", "Narrate", "/api/doc/audio", "speechSynthesis", "createCinemaStage", "springMove"):
            self.assertIn(sym, ce)
        self.assertNotIn("Math.random()", ce)
        self.assertNotIn("Date.now()", ce)
        self.assertNotIn("style=", ce)
        self.assertNotIn("alert(", ce)

        # Duplicate dark CSS pseudo-tooltip removed cleanly while keeping native title tooltips
        css = (ROOT / "doc_shared" / "v530_doc.css").read_text(encoding="utf-8")
        self.assertNotIn("kb-tip-wrap[data-tip]", css)
        sh = (ROOT / "doc_shared" / "shell.js").read_text(encoding="utf-8")
        self.assertNotIn("kb-tip-wrap", sh)
        self.assertNotIn("data-tip", sh)
        self.assertIn('title="', sh)
        enh = (ROOT / "doc_shared" / "v530_doc_enhancer.js").read_text(encoding="utf-8")
        self.assertNotIn("kb-tip-wrap", enh)
        self.assertNotIn("data-tip", enh)

        guide = (ROOT / "doc_prompts" / "SHOW-GUIDE.md").read_text(encoding="utf-8")
        for tok in ("full HTML5 Canvas 2D", "narration", "liveT", "DPR=2"):
            self.assertIn(tok, guide)
        for banned in ("beats (4 beats", "physical_analogy", "Shared Camshaft"):
            self.assertNotIn(banned, guide)

    def test_04_wire_v540_prompt_injection_and_http_audio_route(self):
        self.assertEqual(wire_v540.main(["--check"]), 0)

        # Idempotent patcher check on sample snippet
        sample_store = '    "feedback_retention_days": 120,\n}'
        p1 = wire_v540.patch_kb_doc_store(sample_store)
        self.assertEqual(p1, wire_v540.patch_kb_doc_store(p1))
        self.assertIn('"tts_enabled": True', p1)

        # End-to-end build_show_prompt + mocked run_show_generate + live HTTP /api/doc/audio
        ep = self.board / "demo" / "core"
        ep.mkdir(parents=True)
        (self.board / "demo" / "project.md").write_text("# Demo\n", encoding="utf-8")
        (ep / "epic.md").write_text("---\nstatus: active\n---\nGate.\n", encoding="utf-8")
        (ep / "T001-gate.md").write_text("---\nid: T001\ntitle: Star lock\nstatus: done\n---\n## Outcome\nEnforce star socket.\n", encoding="utf-8")
        kb_doc_store.upsert_section(
            self.board, "demo", "core",
            title="Core Gate", tell_html="<p>Star lock</p>", version="V1.0.0",
            source_tickets=["demo/core/T001"],
        )

        prompt = kb_doc_runner.build_show_prompt(self.board, "demo", "core")
        self.assertIn("constraint_evidence", prompt)
        self.assertIn("Star lock", prompt)

        fake_payload = {
            "storyboard": {
                "physical_analogy": "Star socket & token",
                "zoom_target": "socket",
                "beats": [
                    {"label": "1. Naive Pass", "start": 0, "end": 4, "but": "Square stamp slips through", "so": "Star notch stops bad tokens", "term": "Star Socket", "narration": "Square tokens fail when the star socket locks the slot."}
                ],
            },
            "show_js": "export function mountShow(c, engine, meta) { return engine.mount(c, { duration: 4, beats: [{label:'Beat',start:0,end:4,but:'x',so:'y',term:'Socket',narration:'Hi'}], meta, render() {} }); }",
            "show_subtitle": "Constraint-first explainer",
            "show_companion_html": "<p>Star notch stops bad tokens.</p>",
            "resolve_feedback": [],
        }

        def fake_exec(cmd_info, timeout_s):
            return 0, json.dumps(fake_payload), ""

        res = kb_doc_runner.run_show_generate(self.board, "demo", "core", executor=fake_exec)
        self.assertTrue(res["ok"])
        self.assertEqual(res["tts_engine"], "speechSynthesis-fallback")

        wav_file = self.board / "demo" / "doc" / "sections" / "core" / "audio" / "beat-01.wav"
        kb_doc_tts.write_silent_wav(wav_file, duration_s=0.1)

        httpd = viewer.KanbanServer(self.board, 0)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        try:
            with urlopen(f"{base}/health") as r:
                self.assertIn(json.loads(r.read().decode("utf-8"))["version"], ("5.4.0", "5.4.1", "5.5.0", "5.5.1", "5.5.2", "5.5.3", "5.5.4", "5.5.5", "5.5.6", "5.5.7", "5.5.8", "5.6.0", "5.6.1", "5.6.2", "5.6.3", "5.7.0", "5.7.4", "5.7.5", "5.7.6"))
                self.assertIn("media-src 'self'", r.headers.get("Content-Security-Policy", ""))
            with urlopen(f"{base}/api/doc/audio?project=demo&slug=core&file=manifest.json") as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(json.loads(r.read().decode("utf-8"))["engine"], "speechSynthesis-fallback")
            with urlopen(f"{base}/api/doc/audio?project=demo&slug=core&file=beat-01.wav") as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.headers.get("Content-Type"), "audio/wav")
                self.assertEqual(r.read()[:4], b"RIFF")
            with self.assertRaises(HTTPError) as ctx:
                urlopen(f"{base}/api/doc/audio?project=demo&slug=core&file=../meta.json")
            self.assertEqual(ctx.exception.code, 404)
            # Project/slug traversal must fail validation with HTTP 400 (even if target exists outside board)
            outside_manifest = Path(self.tmp.name) / "outside_proj" / "doc" / "sections" / "core" / "audio" / "manifest.json"
            outside_manifest.parent.mkdir(parents=True, exist_ok=True)
            outside_manifest.write_text('{"leaked": true}', encoding="utf-8")
            with self.assertRaises(HTTPError) as ctx2:
                urlopen(f"{base}/api/doc/audio?project=../outside_proj&slug=core&file=manifest.json")
            self.assertEqual(ctx2.exception.code, 400)
            with self.assertRaises(HTTPError) as ctx3:
                urlopen(f"{base}/api/doc/audio?project=demo&slug=../../outside&file=manifest.json")
            self.assertEqual(ctx3.exception.code, 400)
        finally:
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
