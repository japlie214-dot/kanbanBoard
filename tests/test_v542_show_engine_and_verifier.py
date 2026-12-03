#!/usr/bin/env python3
"""tests/test_v542_show_engine_and_verifier.py — HiDPI CinemaEngine API + Node Proxy verifier tests."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import kb_doc_runner  # noqa: E402
import kb_doc_show_verify  # noqa: E402
import kb_doc_store  # noqa: E402


GOOD_CUSTOM_SHOW = r'''export function mountShow(container, engine, meta) {
  const beats = [
    { label: "1. Baseline Coop", start: 0, end: 4, but: "Plain rolls drift on replay", so: "Seed dial locks roll state", term: "hashSeed", narration: "A locked dial replays identically." },
    { label: "2. Weather & Gold", start: 4, end: 8, but: "Flat prices miss surges", so: "Vane shifts 3x gold eggs", term: "GOLDEN_MULT=3", narration: "Weather shifts prices and golden yields." }
  ];
  return engine.mount(container, {
    duration: 8,
    beats,
    meta,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);
      const u = engine.easeSpring(engine.smoothstep(0.4, 2.2, t));
      const angle = engine.lerp(0, Math.PI * 1.4, engine.smoothstep(0, 7.5, t));
      engine.drawDial(ctx, 140, 130, 34, angle, { stroke: "#F59E0B" });
      engine.drawCoin(ctx, 290, engine.lerp(90, 140, u), 14, { label: "45c" });
      engine.drawCurvedArrow(ctx, 180, 125, 270, 132, { color: "#38BDF8", pulse: (t * 0.5) % 1 });
      ctx.fillStyle = "#F8FAFC";
      ctx.font = "bold 11px sans-serif";
      ctx.fillText("COOP", 120, 190);
      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}'''


class TestV542ShowOverhaul(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.board = Path(self.tmp.name) / "board"
        self.board.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_hidpi_unpixelated_css_and_api_contract_fixes(self):
        css = (ROOT / "doc_shared" / "base.css").read_text(encoding="utf-8")
        self.assertNotIn("image-rendering: pixelated", css)

        ce = (ROOT / "doc_shared" / "cinema-engine.js").read_text(encoding="utf-8")
        for sym in ("DPR = 2", "easeSpring", "drawCurvedArrow", "drawCoin", "drawPadlock", "drawDial", "drawBadge"):
            self.assertIn(sym, ce)
        self.assertNotIn("Math.random()", ce)
        self.assertNotIn("Date.now()", ce)

        guide = (ROOT / "doc_prompts" / "SHOW-GUIDE.md").read_text(encoding="utf-8")
        for tok in ("boilOffset", "scalar", "easeSpring", "full HTML5 Canvas 2D", "physical_analogy", "zoom_target", "BUT", "SO"):
            self.assertIn(tok, guide)

        # Verify actual JS execution semantics of fixed CinemaEngine APIs via Node
        node = shutil.which("node")
        if node:
            probe = r'''
import fs from "node:fs";
import vm from "node:vm";
const ops = [];
const ctx = {
  measureText: (s) => ({ width: String(s).length * 6 }),
  createRadialGradient: () => ({ addColorStop() {} }),
  save() {}, restore() {}, setTransform() {}, translate() {}, scale() {}, rotate() {},
  beginPath() {}, closePath() {}, setLineDash() {}, moveTo() {}, lineTo() {}, arc() {},
  rect() {}, roundRect() {}, fillRect() {}, strokeRect() {},
  quadraticCurveTo() {}, fill() {}, stroke() {},
  fillText(t, x, y) { ops.push({ t, x, y, strokeStyle: this.strokeStyle, fillStyle: this.fillStyle }); },
  strokeStyle: "", fillStyle: "", font: "", textAlign: "", globalAlpha: 1, lineWidth: 1,
};
const win = {
  addEventListener() {}, removeEventListener() {}, requestAnimationFrame: () => 1, cancelAnimationFrame() {},
  performance: { now: () => 0 },
  document: { createElement: () => ({ className: "", style: {}, attrs: {}, children: [], classList: { toggle() {} }, setAttribute() {}, addEventListener() {}, appendChild(c) { this.children.push(c); return c; }, getContext: () => ctx }) },
};
vm.createContext(Object.assign(win, { window: win, Math, Number, String, Array, Object, JSON }));
vm.runInContext(fs.readFileSync(process.argv[1], "utf8"), win);
const E = win.CinemaEngine;
const es0 = E.easeSpring(0), es5 = E.easeSpring(0.5), es1 = E.easeSpring(1);
const smLegacyBug = E.springMove(0, 1, 0.5);
E.drawHudCapsule(ctx, 14, 10, "CHICKEN-FARM // RELAY BUILD", { bg: "#111", fg: "#eee" });
const hudTxt = ops[ops.length - 1].t;
E.drawBrassTag(ctx, 240, 150, "Longer Label", { fill: "#111", stroke: "#10B981" });
const tagEntry = ops[ops.length - 1];
E.drawSparks(ctx, 100, 100, 0.5, { color: "#EF4444" });
const sparkColor = ctx.strokeStyle;
console.log(JSON.stringify({ es0, es5, es1, smLegacyBug, hudTxt, tagX: tagEntry.x, sparkColor }));
'''
            res = subprocess.run(
                [node, "--input-type=module", "-e", probe, str(ROOT / "doc_shared" / "cinema-engine.js")],
                capture_output=True, text=True, check=True, timeout=10,
            )
            out = json.loads(res.stdout.strip())
            self.assertEqual(out["es0"], 0)
            self.assertEqual(out["es1"], 1)
            self.assertGreater(out["es5"], 0.4)
            self.assertGreater(out["smLegacyBug"], 0.4)
            self.assertEqual(out["hudTxt"], "CHICKEN-FARM // RELAY BUILD")
            self.assertLess(out["tagX"], 240, "Object-arg drawBrassTag should center around x=240")
            self.assertEqual(out["sparkColor"].lower(), "#ef4444")

    def test_02_show_verifier_positive_and_pluto_negatives(self):
        ok_res = kb_doc_show_verify.verify_show_js(GOOD_CUSTOM_SHOW, strict=True)
        self.assertTrue(ok_res["ok"], f"Expected clean custom show to pass strict verifier: {ok_res}")

        # Pluto negative 1: boil.y NaN trap (the exact bug that vanished VM RUN A/B in chicken-farm)
        nan_show = r'''export function mountShow(c, engine, meta) {
  return engine.mount(c, {
    duration: 4,
    beats: [{ label: "B", start: 0, end: 4, caption: "c" }],
    meta,
    render(ctx, { t }) {
      const boil = engine.boilOffset(t, 0.7);
      engine.drawCapsule(ctx, 44, 72 + boil.y * 0.3, 120, 80, { label: "VANISHED" });
    }
  });
}'''
        nan_res = kb_doc_show_verify.verify_show_js(nan_show, strict=True)
        self.assertFalse(nan_res["ok"])
        self.assertTrue(any("NaN" in e or ".y" in e for e in nan_res["fatal"]))

        # Pluto negative 2: frozen static render flagged under strict=True
        frozen_show = r'''export function mountShow(c, engine, meta) {
  return engine.mount(c, {
    duration: 4,
    beats: [{ label: "B", start: 0, end: 4, caption: "c" }],
    meta,
    render(ctx) {
      ctx.fillStyle = "#111";
      ctx.fillRect(0, 0, 480, 270);
      ctx.fillRect(40, 40, 80, 40);
      ctx.fillRect(140, 40, 80, 40);
      ctx.fillRect(240, 40, 80, 40);
      ctx.fillRect(340, 40, 80, 40);
      ctx.fillStyle = "#fff";
      ctx.fillText("FROZEN", 200, 120);
    }
  });
}'''
        fr_res = kb_doc_show_verify.verify_show_js(frozen_show, strict=True)
        self.assertFalse(fr_res["ok"])
        self.assertTrue(any("static/frozen" in w for w in fr_res["warnings"]))

    def test_03_runner_repairs_broken_show_and_blocks_persistent_nan(self):
        (self.board / "demo" / "core").mkdir(parents=True)
        (self.board / "demo" / "project.md").write_text("# Demo\n", encoding="utf-8")
        kb_doc_store.upsert_section(
            self.board, "demo", "core", title="Core", tell_html="<p>Core spec.</p>", version="V1.0.0"
        )

        # Case 1: Attempt 1 emits NaN, attempt 2 repairs cleanly -> saved
        calls = {"n": 0}
        broken_nan = "export function mountShow(c, engine, meta) { return engine.mount(c, { duration: 4, meta, render(ctx, { t }) { ctx.fillRect(0, 0 / 0, 10, 10); } }); }"

        def flaky_exec(cmd_info, timeout_s):
            calls["n"] += 1
            js = broken_nan if calls["n"] == 1 else GOOD_CUSTOM_SHOW
            return 0, json.dumps({
                "storyboard": {"physical_analogy": "Dial", "beats": [{"label": "1", "start": 0, "end": 4, "narration": "Dial locks."}]},
                "show_js": js,
                "show_subtitle": "Repaired show",
                "show_companion_html": "<p>Safe.</p>",
            }), ""

        res = kb_doc_runner.run_show_generate(self.board, "demo", "core", executor=flaky_exec)
        self.assertTrue(res["ok"], f"Expected repair run to succeed: {res}")
        self.assertEqual(calls["n"], 2)
        saved = kb_doc_store.read_section(self.board, "demo", "core")
        self.assertIn("drawDial", saved["show_js"])

        # Case 2: Both attempts emit fatal NaN -> blocked, old GOOD_CUSTOM_SHOW remains intact
        def always_broken(cmd_info, timeout_s):
            return 0, json.dumps({
                "storyboard": {"physical_analogy": "Bad", "beats": []},
                "show_js": broken_nan,
            }), ""

        res2 = kb_doc_runner.run_show_generate(self.board, "demo", "core", executor=always_broken)
        self.assertFalse(res2["ok"])
        still_good = kb_doc_store.read_section(self.board, "demo", "core")
        self.assertIn("drawDial", still_good["show_js"])


if __name__ == "__main__":
    unittest.main()
