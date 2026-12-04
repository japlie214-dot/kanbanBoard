#!/usr/bin/env python3
"""kb_doc_show_verify.py — Pre-save Node + CinemaEngine + Canvas Proxy verification gate for SHOW modules.

Runs candidate `show.js` against the REAL `doc_shared/cinema-engine.js` in Node.js across multiple
beat timestamps using a Proxy-wrapped Canvas2D context to catch before persistence:
  1. Syntax errors, missing `export function mountShow`, banned patterns (Math.random/Date.now/style=/alert().
  2. Any runtime exception thrown during `mountShow()` or `render()`.
  3. Any `NaN` or `Infinity` coordinate/dimension passed to Canvas (`ctx`) or `CinemaEngine` (e.g. `boil.y`).
  4. Quality warnings (when `strict=True`): completely frozen animation across beats, empty render,
     or excessive off-canvas clipping (`x < -12` / `x > 492`).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent

_NODE_HARNESS = r'''
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { pathToFileURL } from "node:url";

const enginePath = process.argv[2];
const showPath = process.argv[3];
const strict = process.argv[4] === "1";

const ops = [];
const nanHits = [];
const clipHits = [];
const camOffsetHits = [];
let currentCamZoom = 1;
let matrixDepth = 0;
let inCamDepth = 0;
let curMat = [1, 0, 0, 1, 0, 0];
const matStack = [];
let camStageIn = 0;
let camStageOff = 0;

function mulMat(m, a, b, c, d, e, f) {
  return [
    m[0] * a + m[2] * b,
    m[1] * a + m[3] * b,
    m[0] * c + m[2] * d,
    m[1] * c + m[3] * d,
    m[0] * e + m[2] * f + m[4],
    m[1] * e + m[3] * f + m[5],
  ];
}
function txPt(x, y) {
  return [curMat[0] * x + curMat[2] * y + curMat[4], curMat[1] * x + curMat[3] * y + curMat[5]];
}
function trackCamOp(x, y) {
  if (inCamDepth <= 0) return;
  const [sx, sy] = txPt(x, y);
  if (sx >= 0 && sx <= 480 && sy >= 20 && sy <= 250) camStageIn += 1;
  else if (sx < -16 || sx > 496 || sy < -16 || sy > 268) camStageOff += 1;
}

function checkArgs(name, args) {
  for (let i = 0; i < args.length; i++) {
    const v = args[i];
    if (typeof v === "number" && !Number.isFinite(v)) {
      nanHits.push(`${name}(arg[${i}]=${String(v)})`);
    }
  }
}

const fakeGrad = { addColorStop() {} };
const targetCtx = {
  measureText(s) { return { width: String(s || "").length * 6.0 }; },
  createRadialGradient(...a) { checkArgs("createRadialGradient", a); return fakeGrad; },
  createLinearGradient(...a) { checkArgs("createLinearGradient", a); return fakeGrad; },
  save() { matrixDepth += 1; matStack.push(curMat.slice()); ops.push("save"); },
  restore() { matrixDepth = Math.max(0, matrixDepth - 1); if (matStack.length) curMat = matStack.pop(); ops.push("restore"); },
  setTransform(...a) { checkArgs("setTransform", a); curMat = [1, 0, 0, 1, 0, 0]; },
  translate(x, y) { checkArgs("translate", [x, y]); if (Number.isFinite(x) && Number.isFinite(y)) curMat = mulMat(curMat, 1, 0, 0, 1, x, y); ops.push(`tr:${Math.round(x)},${Math.round(y)}`); },
  scale(x, y) { checkArgs("scale", [x, y]); if (Number.isFinite(x) && Number.isFinite(y)) curMat = mulMat(curMat, x, 0, 0, y, 0, 0); if (matrixDepth === 1 && Number.isFinite(x)) currentCamZoom = x; ops.push(`sc:${Number(x).toFixed(2)}`); },
  rotate(a) { checkArgs("rotate", [a]); if (Number.isFinite(a)) { const c = Math.cos(a), s = Math.sin(a); curMat = mulMat(curMat, c, s, -s, c, 0, 0); } ops.push(`rot:${Number(a).toFixed(2)}`); },
  beginPath() { ops.push("bp"); },
  closePath() {},
  setLineDash() {},
  moveTo(x, y) { checkArgs("moveTo", [x, y]); ops.push(`m:${Math.round(x)},${Math.round(y)}`); },
  lineTo(x, y) { checkArgs("lineTo", [x, y]); ops.push(`l:${Math.round(x)},${Math.round(y)}`); },
  arc(x, y, r, s, e) { checkArgs("arc", [x, y, r, s, e]); trackCamOp(x, y); ops.push(`arc:${Math.round(x)},${Math.round(y)},${Math.round(r)}`); },
  ellipse(x, y, rx, ry, rot, s, e) { checkArgs("ellipse", [x, y, rx, ry, rot, s, e]); trackCamOp(x, y); ops.push(`el:${Math.round(x)},${Math.round(y)}`); },
  rect(x, y, w, h) { checkArgs("rect", [x, y, w, h]); if (w < 380 && h < 220) trackCamOp(x + w / 2, y + h / 2); ops.push(`r:${Math.round(x)},${Math.round(y)},${Math.round(w)}`); },
  roundRect(x, y, w, h, rad) { checkArgs("roundRect", [x, y, w, h, rad]); if (w < 380 && h < 220) trackCamOp(x + w / 2, y + h / 2); ops.push(`rr:${Math.round(x)},${Math.round(y)},${Math.round(w)}`); },
  fillRect(x, y, w, h) { checkArgs("fillRect", [x, y, w, h]); if (w < 380 && h < 220) trackCamOp(x + w / 2, y + h / 2); ops.push(`fr:${Math.round(x)},${Math.round(y)},${Math.round(w)}`); },
  strokeRect(x, y, w, h) { checkArgs("strokeRect", [x, y, w, h]); if (w < 380 && h < 220) trackCamOp(x + w / 2, y + h / 2); ops.push(`sr:${Math.round(x)},${Math.round(y)},${Math.round(w)}`); },
  clearRect(x, y, w, h) { checkArgs("clearRect", [x, y, w, h]); },
  quadraticCurveTo(cpx, cpy, x, y) { checkArgs("quadraticCurveTo", [cpx, cpy, x, y]); ops.push(`qc:${Math.round(x)},${Math.round(y)}`); },
  bezierCurveTo(cp1x, cp1y, cp2x, cp2y, x, y) { checkArgs("bezierCurveTo", [cp1x, cp1y, cp2x, cp2y, x, y]); ops.push(`bc:${Math.round(x)},${Math.round(y)}`); },
  fill() { ops.push("fill"); },
  stroke() { ops.push("stroke"); },
  clip() {},
  font: "600 10px system-ui, sans-serif",
  textAlign: "left",
  fillText(txt, x, y, mw) {
    checkArgs("fillText", mw !== undefined ? [x, y, mw] : [x, y]);
    const s = String(txt || "");
    ops.push(`txt:${s.slice(0, 14)}@${Math.round(x)},${Math.round(y)}`);
    trackCamOp(x, y);
    if (Number.isFinite(x) && Number.isFinite(y)) {
      const [sx, sy] = txPt(x, y);
      const scaleX = Math.hypot(curMat[0], curMat[1]) || 1;
      const m = String(targetCtx.font || "").match(/(\d+(?:\.\d+)?)px/);
      const fs = m ? parseFloat(m[1]) : 10;
      const rawW = s.length * fs * 0.56 * scaleX;
      const estW = mw !== undefined && Number.isFinite(mw) ? Math.min(mw * scaleX, rawW) : rawW;
      const align = String(targetCtx.textAlign || "left").toLowerCase();
      let x0 = sx, x1 = sx + estW;
      if (align === "center") { x0 = sx - estW / 2; x1 = sx + estW / 2; }
      else if (align === "right" || align === "end") { x0 = sx - estW; x1 = sx; }
      if (x0 < -4 || x1 > 484 || sy < -8 || sy > 278) {
        clipHits.push(`fillText(${JSON.stringify(s.slice(0, 28))} @ ${Math.round(x0)}..${Math.round(x1)},${Math.round(sy)})`);
      }
    }
  },
  strokeText(txt, x, y) { checkArgs("strokeText", [x, y]); },
};

const ctxProxy = new Proxy(targetCtx, {
  get(t, prop) {
    if (prop in t) return t[prop];
    return () => {};
  },
  set(t, prop, val) {
    if ((prop === "globalAlpha" || prop === "lineWidth") && typeof val === "number" && !Number.isFinite(val)) {
      nanHits.push(`${String(prop)}=${String(val)}`);
    }
    t[prop] = val;
    return true;
  },
});

function makeEl(tag) {
  return {
    tagName: String(tag || "DIV").toUpperCase(),
    className: "",
    id: "",
    type: "",
    min: "0",
    max: "1000",
    value: "0",
    textContent: "",
    innerHTML: "",
    title: "",
    width: 960,
    height: 540,
    attrs: {},
    children: [],
    classList: { toggle() {}, add() {}, remove() {} },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k] ?? null; },
    addEventListener() {},
    appendChild(c) { this.children.push(c); return c; },
    getContext() { return ctxProxy; },
  };
}

let capturedOpts = null;
const win = {
  addEventListener() {},
  removeEventListener() {},
  requestAnimationFrame() { return 1; },
  cancelAnimationFrame() {},
  performance: { now: () => 0 },
  document: { createElement: makeEl },
};
vm.createContext(Object.assign(win, {
  window: win,
  document: win.document,
  performance: win.performance,
  requestAnimationFrame: win.requestAnimationFrame,
  cancelAnimationFrame: win.cancelAnimationFrame,
  Math,
  Number,
  String,
  Array,
  Object,
  JSON,
}));

const engineCode = fs.readFileSync(enginePath, "utf8");
vm.runInContext(engineCode, win, { filename: "cinema-engine.js" });

const realEngine = win.CinemaEngine;
const engineProxy = Object.assign({}, realEngine, {
  mount(container, opts) { capturedOpts = opts; return realEngine.mount(container, opts); },
  createCinemaStage(container, opts) { capturedOpts = opts; return realEngine.createCinemaStage(container, opts); },
  withCamera(ctx, cam, fn) {
    if (cam && typeof cam.x === "number" && typeof cam.y === "number") {
      if (Math.hypot(cam.x, cam.y) < 30 || cam.x < 40 || cam.x > 440 || cam.y < 30 || cam.y > 240) {
        camOffsetHits.push(`cam(${Math.round(cam.x)},${Math.round(cam.y)})`);
      }
    }
    inCamDepth += 1;
    try { return realEngine.withCamera(ctx, cam, fn); }
    finally { inCamDepth -= 1; }
  },
});

const fatal = [];
const warnings = [];
let stage = null;
try {
  const mod = await import(pathToFileURL(showPath).href);
  if (typeof mod.mountShow !== "function") {
    fatal.push("show.js does not export mountShow(container, engine, meta)");
  } else {
    const host = makeEl("div");
    stage = mod.mountShow(host, engineProxy, { project: "verify", slug: "verify" });
    if (!capturedOpts || typeof capturedOpts.render !== "function") {
      if (stage && typeof stage.destroy === "function") {
        warnings.push("mountShow returned custom stage without calling engine.mount(container, { render })");
      } else {
        fatal.push("mountShow did not call engine.mount/createCinemaStage with render(ctx, state)");
      }
    } else {
      const dur = Number(capturedOpts.duration) > 0 ? Number(capturedOpts.duration) : 12;
      const beats = Array.isArray(capturedOpts.beats) ? capturedOpts.beats : [];
      const sigs = new Set();
      let minOps = 999999;
      for (let i = 0; i < 8; i++) {
        const t = Math.min(dur - 0.05, 0.1 + (dur * i) / 8);
        ops.length = 0;
        currentCamZoom = 1;
        matrixDepth = 0;
        inCamDepth = 0;
        curMat = [1, 0, 0, 1, 0, 0];
        matStack.length = 0;
        capturedOpts.render(ctxProxy, {
          t, liveT: t, duration: dur, beats, meta: { project: "verify", slug: "verify" },
          width: realEngine.W, height: realEngine.H, engine: engineProxy,
          snap: realEngine.snap, clamp: realEngine.clamp, lerp: realEngine.lerp,
          smoothstep: realEngine.smoothstep, easeSpring: realEngine.easeSpring,
          springMove: realEngine.springMove, springTrack: realEngine.springTrack,
          springProgress: realEngine.springProgress, easeOutCubic: realEngine.easeOutCubic,
          easeInQuad: realEngine.easeInQuad, stagger: realEngine.stagger,
          breathe: realEngine.breathe, boilStep: realEngine.boilStep,
          boilOffset: realEngine.boilOffset, createRNG: realEngine.createRNG,
          ditherRect: realEngine.ditherRect, drawCallout: realEngine.drawCallout,
          drawHudCapsule: realEngine.drawHudCapsule, drawScanlinesAndVignette: realEngine.drawScanlinesAndVignette,
          withCamera: realEngine.withCamera, drawBackdrop: realEngine.drawBackdrop,
          drawVignette: realEngine.drawVignette, drawStarPath: realEngine.drawStarPath,
          drawCapsule: realEngine.drawCapsule, drawSocket: realEngine.drawSocket,
          drawKeyPiece: realEngine.drawKeyPiece, drawPipe: realEngine.drawPipe,
          drawBadge: realEngine.drawBadge, drawBrassTag: realEngine.drawBrassTag,
          drawSparks: realEngine.drawSparks, drawCurvedArrow: realEngine.drawCurvedArrow,
          drawCoin: realEngine.drawCoin, drawPadlock: realEngine.drawPadlock,
          drawDial: realEngine.drawDial, drawSafeHud: realEngine.drawSafeHud,
          drawGear: realEngine.drawGear, drawScaleBeam: realEngine.drawScaleBeam,
          drawTank: realEngine.drawTank, drawChannel: realEngine.drawChannel,
        });
        minOps = Math.min(minOps, ops.length);
        sigs.add(ops.join("|"));
      }
      if (nanHits.length) fatal.push(`NaN/Infinity draw args detected: ${nanHits.slice(0, 4).join(", ")}`);
      if (camStageIn + camStageOff >= 8 && (camStageOff > camStageIn || (camOffsetHits.length >= 4 && camStageOff > 0))) {
        warnings.push(`Foreground camera target displaced scene off-canvas (${camStageIn} in-view vs ${camStageOff} off-screen; neutral withCamera center is {x:240,y:135,zoom:1}, not {x:0,y:0})`);
      }
      if (clipHits.length > 3) warnings.push(`Off-canvas clipped text: ${clipHits.slice(0, 3).join(", ")}`);
      if (minOps < 6) warnings.push(`Too few canvas draw operations per frame (${minOps} < 6)`);
      if (sigs.size < 2) warnings.push("Animation appears completely static/frozen across all beats");
    }
  }
} catch (err) {
  fatal.push(`Runtime error in show.js: ${err && err.message ? err.message : String(err)}`);
} finally {
  if (stage && typeof stage.destroy === "function") {
    try { stage.destroy(); } catch (_) {}
  }
}

console.log(JSON.stringify({ ok: fatal.length === 0 && (!strict || warnings.length === 0), fatal, warnings }));
'''


def verify_show_js(show_js: str, *, strict: bool = False) -> dict[str, Any]:
    """Verify candidate show.js for CSP hygiene, syntax, NaN coordinates, runtime errors, and liveness."""
    fatal: list[str] = []
    warnings: list[str] = []
    src = str(show_js or "").strip()
    if not src:
        return {"ok": False, "fatal": ["Empty show_js."], "warnings": []}

    for banned, label in (
        ("Math.random(", "Banned Math.random() call"),
        ("Date.now(", "Banned Date.now() call"),
        ("style=", "Banned inline style= attribute"),
        ("alert(", "Banned alert() call"),
    ):
        if banned in src:
            fatal.append(f"{label} in show_js")

    if "export function mountShow" not in src:
        fatal.append("Missing required `export function mountShow(container, engine, meta)`")

    if re.search(r"\bboilOffset\s*\([^)]*\)", src) and re.search(r"\bboil\.(?:x|y)\b", src):
        fatal.append("Accessed `.x`/`.y` on scalar `engine.boilOffset(...)` (produces NaN)")

    if fatal:
        return {"ok": False, "fatal": fatal, "warnings": warnings}

    node = shutil.which("node")
    if not node:
        return {"ok": True, "fatal": [], "warnings": warnings, "skipped_node": True}

    engine_path = REPO_ROOT / "doc_shared" / "cinema-engine.js"
    if not engine_path.is_file():
        return {"ok": True, "fatal": [], "warnings": warnings, "skipped_engine_missing": True}

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        show_file = tdir / "candidate.show.mjs"
        harness_file = tdir / "harness.mjs"
        show_file.write_text(src, encoding="utf-8")
        harness_file.write_text(_NODE_HARNESS, encoding="utf-8")
        try:
            res = subprocess.run(
                [node, str(harness_file), str(engine_path), str(show_file), "1" if strict else "0"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
            if res.returncode != 0:
                msg = (res.stderr or res.stdout or "").strip()[-320:]
                return {"ok": False, "fatal": [f"Node check failed: {msg}"], "warnings": warnings}
            data = json.loads((res.stdout or "{}").strip().splitlines()[-1])
            return {
                "ok": bool(data.get("ok")),
                "fatal": list(data.get("fatal") or []),
                "warnings": list(data.get("warnings") or []),
            }
        except Exception as exc:
            return {"ok": False, "fatal": [f"SHOW verification exception: {exc}"], "warnings": warnings}
