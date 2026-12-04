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
        for tok in ("boilOffset", "scalar", "easeSpring", "full HTML5 Canvas 2D", "withCamera", "narration"):
            self.assertIn(tok, guide)
        # Ensure we do not force fixed beat counts or artificial props onto kb-doc
        self.assertNotIn("beats (4 beats", guide)
        self.assertNotIn("Meshing Gears", guide)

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

    def test_04_mechanical_cutaway_helpers_and_audio_beat_sync(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        probe = r'''
import fs from "node:fs";
import vm from "node:vm";

const src = fs.readFileSync(process.argv[1], "utf8");

const createdAudios = [];
let rafCb = null;
let fakeNow = 0;

function makeEl(tag) {
  const el = {
    tagName: tag.toUpperCase(),
    className: "",
    textContent: "",
    innerHTML: "",
    type: "",
    min: "",
    max: "",
    value: "0",
    width: 0,
    height: 0,
    title: "",
    attrs: {},
    children: [],
    classList: {
      classes: new Set(),
      toggle(c, on) { if (on) this.classes.add(c); else this.classes.delete(c); },
      contains(c) { return this.classes.has(c); },
    },
    setAttribute(k, v) { this.attrs[k] = v; },
    appendChild(ch) { this.children.push(ch); return ch; },
    addEventListener(ev, fn) { el._ev = el._ev || {}; el._ev[ev] = fn; },
    click() { if (this._ev && this._ev.click) this._ev.click({ preventDefault() {} }); },
    getContext() {
      const ops = [];
      const noop = () => {};
      return {
        ops,
        save: noop, restore: noop, setTransform: noop, translate: noop, scale: noop, rotate: noop,
        beginPath: noop, closePath: noop, fill: noop, stroke: noop, clip: noop,
        moveTo: noop, lineTo: noop, quadraticCurveTo: noop, bezierCurveTo: noop,
        arc: (...a) => ops.push({ op: "arc", a }),
        ellipse: (...a) => ops.push({ op: "ellipse", a }),
        rect: (...a) => ops.push({ op: "rect", a }),
        roundRect: (...a) => ops.push({ op: "roundRect", a }),
        fillRect: (...a) => ops.push({ op: "fillRect", a }),
        strokeRect: (...a) => ops.push({ op: "strokeRect", a }),
        fillText: (txt, x, y) => ops.push({ op: "fillText", txt, x, y }),
        measureText: (txt) => ({ width: String(txt).length * 6 }),
        createLinearGradient: () => ({ addColorStop: noop }),
        createRadialGradient: () => ({ addColorStop: noop }),
        setLineDash: noop,
      };
    },
  };
  return el;
}

class FakeAudio {
  constructor(src) {
    this.src = src;
    this.onended = null;
    this.onerror = null;
    createdAudios.push(this);
  }
  play() { return Promise.resolve(); }
  pause() {}
}

const sandbox = {
  window: null,
  document: {
    createElement: (tag) => makeEl(tag),
  },
  addEventListener: () => {},
  removeEventListener: () => {},
  performance: { now: () => fakeNow },
  requestAnimationFrame: (cb) => { rafCb = cb; return 1; },
  cancelAnimationFrame: () => {},
  fetch: () => Promise.resolve({
    ok: true,
    json: () => Promise.resolve({
      beats: [
        { index: 0, file: "beat_0.wav", duration_s: 6.0, text: "Weight pushes lever down." },
        { index: 1, file: "beat_1.wav", duration_s: 3.0, text: "Valve opens tank." },
      ],
    }),
  }),
  Audio: FakeAudio,
  setTimeout,
  clearTimeout,
  console,
  Math,
  Number,
  String,
  Array,
  Object,
  Set,
  JSON,
  Promise,
  encodeURIComponent,
};
sandbox.window = sandbox;
vm.runInNewContext(src, sandbox);

const E = sandbox.CinemaEngine;
const frames = [];
const container = makeEl("div");
const stage = E.mount(container, {
  duration: 6,
  beats: [
    { label: "BEAM", start: 0, end: 3, narration: "Weight pushes lever down." },
    { label: "TANK", start: 3, end: 6, narration: "Valve opens tank." },
  ],
  meta: { project: "demo", slug: "core" },
  render(ctx, args) {
    frames.push({ t: Number(args.t.toFixed(3)), liveT: Number(args.liveT.toFixed(3)) });
    E.drawGear(ctx, 100, 100, 24, args.liveT, { teeth: 10, pinned: true });
    E.drawScaleBeam(ctx, 240, 120, 60, 0.2, {});
    E.drawTank(ctx, 360, 100, 40, 60, 0.65, { waveT: args.liveT });
    E.drawChannel(ctx, [[120, 100], [360, 100]], { pulse: args.liveT, drops: 3 });
  },
});

const barChildren = container.children[0].children[2].children;
const narrateBtn = barChildren[2];
const volBox = barChildren[3];
const volSlider = volBox.children[1];
const volOut = volBox.children[2];
const defaultVol = stage.getVolume();
const defaultVolLabel = volOut.textContent;
narrateBtn.click();
await new Promise((r) => setTimeout(r, 20));

const busyOnStart = stage.isSpeechBusy() && stage.isNarrating();
const initialAudioVol = createdAudios[0].volume;

// Slider input sets 0-100% and updates active Audio volume immediately
volSlider.value = "35";
volSlider._ev.input();
const afterSlideVol = stage.getVolume();
const afterSlideLabel = volOut.textContent;
const liveAudioVol = createdAudios[0].volume;

// Clamping & NaN Pluto boundary checks
const clampedHigh = stage.setVolume(180);
const clampedLow = stage.setVolume(-25);
const ignoredNaN = stage.setVolume("not-a-number");
stage.setVolume(60);

// Pluto edge case: vsync timestamp slightly earlier than performance.now() must clamp dt >= 0 (never negative elapsed!)
rafCb(fakeNow - 15);
const firstTickT = frames[frames.length - 1].t;

// Step RAF across 0.0 -> 4.0s while Beat 0 audio has NOT ended yet:
// t must hold near curEnd - 0.08 (= 2.92s) while liveT continues advancing!
for (let i = 0; i < 80; i++) {
  fakeNow += 50;
  rafCb(fakeNow);
}
const heldFrame = frames[frames.length - 1];

// Finish Beat 0 audio and advance RAF 5 steps -> t must cross 3.0 into Beat 1!
createdAudios[0].onended();
for (let i = 0; i < 5; i++) {
  fakeNow += 50;
  rafCb(fakeNow);
}
const releasedFrame = frames[frames.length - 1];
const nextBeatAudioVol = createdAudios[1] ? createdAudios[1].volume : null;

console.log(JSON.stringify({
  defaultVol,
  defaultVolLabel,
  initialAudioVol,
  afterSlideVol,
  afterSlideLabel,
  liveAudioVol,
  clampedHigh,
  clampedLow,
  ignoredNaN,
  nextBeatAudioVol,
  sliderMin: volSlider.min,
  sliderMax: volSlider.max,
  busyOnStart,
  firstTickT,
  audioCount: createdAudios.length,
  heldT: heldFrame.t,
  heldLiveT: heldFrame.liveT,
  releasedT: releasedFrame.t,
  hasMechanical: typeof E.drawGear === "function" && typeof E.drawScaleBeam === "function" && typeof E.drawTank === "function" && typeof E.drawChannel === "function",
}));
stage.destroy();
'''
        res = subprocess.run(
            [node, "--input-type=module", "-e", probe, str(ROOT / "doc_shared" / "cinema-engine.js")],
            capture_output=True, text=True, check=True, timeout=15,
        )
        out = json.loads(res.stdout.strip())
        self.assertEqual(out["defaultVol"], 100)
        self.assertEqual(out["defaultVolLabel"], "100%")
        self.assertEqual(out["initialAudioVol"], 1.0)
        self.assertEqual(out["sliderMin"], "0")
        self.assertEqual(out["sliderMax"], "100")
        self.assertEqual(out["afterSlideVol"], 35)
        self.assertEqual(out["afterSlideLabel"], "35%")
        self.assertAlmostEqual(out["liveAudioVol"], 0.35, places=3)
        self.assertEqual(out["clampedHigh"], 100)
        self.assertEqual(out["clampedLow"], 0)
        self.assertEqual(out["ignoredNaN"], 0)
        self.assertAlmostEqual(out["nextBeatAudioVol"], 0.6, places=3)
        self.assertTrue(out["hasMechanical"])
        self.assertGreaterEqual(out["firstTickT"], 0.0, f"RAF vsync earlier than lastNow caused negative elapsed: {out}")
        self.assertTrue(out["busyOnStart"])
        self.assertLessEqual(out["heldT"], 2.95, f"Video should hold before beat 0 end while audio speaks: {out}")
        self.assertGreaterEqual(out["heldT"], 2.85)
        self.assertGreater(out["heldLiveT"], 3.5, "liveT ambient physics should keep flowing during speech hold")
        self.assertGreater(out["releasedT"], 3.0, f"Video should advance past beat 0 once audio.onended fires: {out}")
        self.assertGreaterEqual(out["audioCount"], 2, "Beat 1 audio should trigger immediately after beat 0 ends")

    def test_05_verifier_catches_camera_zero_origin_displacement_and_prompts_stage_contract(self):
        displaced_show = r'''export function mountShow(container, engine, meta) {
  const beats = [
    { label: "One", start: 0, end: 2, caption: "Zero cam breaks framing", narration: "Zero cam shifts props off bottom." },
    { label: "Two", start: 2, end: 4, caption: "Still shifted off bottom", narration: "Props remain below y=270." },
  ];
  return engine.mount(container, {
    duration: 4,
    beats,
    meta,
    render(ctx, { t }) {
      ctx.fillStyle = "#111";
      ctx.fillRect(0, 0, 480, 270);
      engine.withCamera(ctx, { x: 0, y: 0, zoom: 1 }, () => {
        for (let i = 0; i < 4; i++) {
          ctx.fillStyle = "#f59e0b";
          ctx.fillRect(80 + i * 70 + t * 5, 170, 40, 40);
          ctx.arc(100 + i * 70, 185, 12, 0, Math.PI * 2);
          ctx.textAlign = "center";
          ctx.fillText("Prop", 100 + i * 70, 220);
        }
      });
    },
  });
}
'''
        res_bad = kb_doc_show_verify.verify_show_js(displaced_show, strict=True)
        self.assertFalse(res_bad["ok"], f"Expected strict fail on {{x:0,y:0}} camera displacement: {res_bad}")
        self.assertTrue(any("240" in w and "135" in w for w in res_bad["warnings"]), res_bad)

        res_ok = kb_doc_show_verify.verify_show_js(displaced_show.replace("x: 0, y: 0", "x: 240, y: 135"), strict=True)
        self.assertTrue(res_ok["ok"], f"Expected neutral {{x:240,y:135}} camera to pass: {res_ok}")

        (self.board / "demo" / "core").mkdir(parents=True, exist_ok=True)
        (self.board / "demo" / "project.md").write_text("# Demo\n", encoding="utf-8")
        kb_doc_store.upsert_section(
            self.board, "demo", "core", title="Core", tell_html="<p>Core spec.</p>", version="V1.0.0"
        )
        d_prompt = kb_doc_runner.build_show_director_prompt(self.board, "demo", "core")
        self.assertIn("Stage 1 of 2", d_prompt)
        a_prompt = kb_doc_runner.build_show_animator_prompt(self.board, "demo", "core", {"real_world_scenario": "Bakery"})
        self.assertIn("Stage 2 of 2", a_prompt)
        self.assertIn("{ x: 240, y: 135, zoom: 1 }", a_prompt)


if __name__ == "__main__":
    unittest.main()
