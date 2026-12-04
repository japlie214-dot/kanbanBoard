/* doc_shared/cinema-engine.js — KanbanBoard v5.4.2 HiDPI CinemaEngine (full v1+v2+v2.1 compat)
 *
 * Director, camera & playback rig for 480x270 logical widescreen Canvas rendered at 2x HiDPI (960x540):
 *   - Crisp anti-aliased vector rendering (DPR=2 backing store, logical 480x270 coordinates)
 *   - Unambiguous deterministic springs: `easeSpring(progress 0..1)` & `springMove(t, t0, from, to)`
 *   - Forgiving physical/vector helpers (`drawBadge`, `drawBrassTag`, `drawPipe`, `drawSparks`, `drawKeyPiece`,
 *     `drawCurvedArrow`, `drawCoin`, `drawPadlock`, `drawDial`) plus full native Canvas 2D freedom via `ctx`
 *   - Engine-owned Safe HUD & two-phase `BUT -> SO + TERM` Caption Pocket + `🔇/🔊 Narrate` toggle
 *   - Strict-CSP compliant: zero inline styles, zero non-deterministic RNG, zero wall-clock timers.
 */
(function (global) {
  "use strict";

  const W = 480;
  const H = 270;
  const DPR = 2;
  const WIDTH = W;
  const HEIGHT = H;

  const BAYER_4X4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
  ];

  const SPRING = {
    snappy:  { omega: 14.0, zeta: 0.72 },
    smooth:  { omega: 9.0,  zeta: 0.88 },
    heavy:   { omega: 7.5,  zeta: 0.78 },
    playful: { omega: 12.0, zeta: 0.52 },
  };

  const PRESETS = {
    snappy: { stiffness: 220, damping: 18 },
    smooth: { stiffness: 140, damping: 18 },
    heavy:  { stiffness: 90,  damping: 16 },
  };

  const DEFAULT_THEME = {
    bg: "#090E17",
    grid: "#182438",
    accent: "#3B82F6",
    ok: "#10B981",
    warn: "#F59E0B",
    danger: "#F43F5E",
    sky: "#38BDF8",
    text: "#F8FAFC",
    muted: "#94A3B8",
    hudBg: "rgba(9, 14, 23, 0.92)",
  };

  const UI_FONT = "ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
  const MONO_FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";

  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function snap(v) { return Math.round(v) | 0; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoothstep(e0, e1, x) {
    const d = e1 - e0;
    const t = clamp(d === 0 ? (x >= e1 ? 1 : 0) : (x - e0) / d, 0, 1);
    return t * t * (3 - 2 * t);
  }
  function easeOutCubic(u) { const c = clamp(u, 0, 1); return 1 - Math.pow(1 - c, 3); }
  function easeInQuad(u) { const c = clamp(u, 0, 1); return c * c; }

  /** Clean 0..1 overshoot spring curve for progress u in [0, 1]. */
  function easeSpring(u, preset) {
    const x = clamp(Number(u) || 0, 0, 1);
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    const p = SPRING[preset] || SPRING.snappy;
    const elapsed = x * 1.1;
    const wd = p.omega * Math.sqrt(Math.max(0.001, 1 - p.zeta * p.zeta));
    const decay = Math.exp(-p.zeta * p.omega * elapsed);
    const val = 1 - decay * (Math.cos(wd * elapsed) + (p.zeta / Math.sqrt(1 - p.zeta * p.zeta)) * Math.sin(wd * elapsed));
    return x > 0.96 ? lerp(val, 1, (x - 0.96) / 0.04) : val;
  }

  function springProgress(t, t0, preset) {
    const dt = t - t0;
    if (dt <= 0) return 0;
    const p = SPRING[preset] || SPRING.snappy;
    const wd = p.omega * Math.sqrt(Math.max(0.001, 1 - p.zeta * p.zeta));
    const decay = Math.exp(-p.zeta * p.omega * dt);
    const val = 1 - decay * (Math.cos(wd * dt) + (p.zeta / Math.sqrt(1 - p.zeta * p.zeta)) * Math.sin(wd * dt));
    return dt > 2.2 ? 1 : val;
  }

  function springMove(a, b, c, d, preset) {
    // v1 compat: springMove(t, t0, from, to, preset)
    if (arguments.length >= 4 && typeof c === "number" && typeof d === "number") {
      return c + (d - c) * springProgress(a, b, preset);
    }
    // Forgiving compat: springMove(0, 1, progress) -> treat as 0..1 normalized spring
    if (arguments.length === 3 && a === 0 && b === 1 && typeof c === "number") {
      return easeSpring(c);
    }
    // v2 normalized [0..1] response: springMove(elapsed, stiffnessOrPreset, damping)
    const elapsed = a;
    if (elapsed <= 0) return 0;
    const k = typeof b === "string" && PRESETS[b] ? PRESETS[b].stiffness : (b || 160);
    const damp = typeof b === "string" && PRESETS[b] ? PRESETS[b].damping : (c || 16);
    const w0 = Math.sqrt(k);
    const zeta = damp / (2 * w0);
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      return 1 - Math.exp(-zeta * w0 * elapsed) * (Math.cos(wd * elapsed) + (zeta * w0 / wd) * Math.sin(wd * elapsed));
    }
    return 1 - Math.exp(-w0 * elapsed) * (1 + w0 * elapsed);
  }

  function springTrack(t, keyframes, preset) {
    if (!keyframes || !keyframes.length) return 0;
    let val = keyframes[0][1];
    for (let i = 1; i < keyframes.length; i++) {
      const [kt, kv] = keyframes[i];
      if (t >= kt) val = springMove(t, kt, val, kv, preset);
    }
    return val;
  }

  function stagger(t, idx, stepSec, delaySec) {
    return delaySec !== undefined
      ? Math.max(0, t - (delaySec || 0) - idx * (stepSec || 0.1))
      : Math.max(0, t - idx * (stepSec || 0.1));
  }

  function breathe(t, amp, freq) {
    return Math.sin(t * (freq || 2.2)) * (amp || 1.5);
  }

  function createRNG(seed) {
    let s = (seed || 1) >>> 0;
    return function () {
      s = (Math.imul(1664525, s) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  function boilStep(t, fps) {
    return Math.floor(t * (fps || 6));
  }

  function boilOffset(t, seed, amp) {
    const r = createRNG((boilStep(t, 6) * 73856093) ^ ((seed || 1) * 19349663));
    return (r() - 0.5) * 2 * (amp || 0.6);
  }

  function ditherRect(ctx, x, y, w, h, colorA, colorB, ratio) {
    const rx = snap(x), ry = snap(y), rw = snap(w), rh = snap(h);
    const thr = clamp(ratio, 0, 1) * 16;
    ctx.fillStyle = colorA;
    ctx.fillRect(rx, ry, rw, rh);
    if (thr <= 0) return;
    ctx.fillStyle = colorB;
    for (let py = 0; py < rh; py += 2) {
      for (let px = 0; px < rw; px += 2) {
        if (BAYER_4X4[(py >> 1) & 3][(px >> 1) & 3] < thr) {
          ctx.fillRect(rx + px, ry + py, 2, 2);
        }
      }
    }
  }

  function drawCallout(ctx, x, y, text, opts) {
    const o = typeof opts === "string" ? { border: opts } : (opts || {});
    ctx.save();
    ctx.globalAlpha = clamp(o.alpha == null ? 1 : o.alpha, 0, 1);
    ctx.font = `600 9.5px ${UI_FONT}`;
    const label = String(text || "");
    const tw = Math.ceil(ctx.measureText(label).width);
    const bw = Math.min(W - 16, tw + 14), bh = 18;
    const rawX = o.align === "center" ? x - bw / 2 : x;
    const bx = clamp(snap(rawX), 8, W - bw - 8);
    const by = clamp(snap(y), 8, H - bh - 8);
    ctx.fillStyle = o.bg || "#0B1120";
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = o.border || "#38BDF8";
    ctx.lineWidth = 1.2;
    ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
    ctx.fillStyle = o.fg || "#F8FAFC";
    ctx.textAlign = "left";
    ctx.fillText(label, bx + 7, by + 12.5, bw - 14);
    ctx.restore();
  }

  function drawHudCapsule(ctx, beatIdx, totalBeats, label, opts) {
    // Detect legacy v1 signature: drawHudCapsule(ctx, x, y, text, opts)
    const isV1 = (typeof beatIdx === "number" && typeof totalBeats === "number" && typeof label === "string" && (arguments.length >= 5 || beatIdx > totalBeats));
    if (isV1) {
      const o = opts || {};
      ctx.save();
      ctx.font = `700 9px ${MONO_FONT}`;
      const tw = Math.ceil(ctx.measureText(label).width);
      const bw = Math.min(W - 16, tw + 14);
      const bx = clamp(snap(beatIdx), 8, W - bw - 8);
      const by = clamp(snap(totalBeats), 6, H - 22);
      ctx.fillStyle = o.bg || "#0B0D12";
      ctx.fillRect(bx, by, bw, 16);
      ctx.strokeStyle = o.border || "#4D8BFF";
      ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, 15);
      ctx.fillStyle = o.fg || "#F2F0E8";
      ctx.textAlign = "left";
      ctx.fillText(label, bx + 7, by + 11.5, bw - 14);
      ctx.restore();
      return;
    }
    const txt = `BEAT ${beatIdx + 1}/${totalBeats} · ${label}`;
    ctx.save();
    ctx.font = `700 9px ${MONO_FONT}`;
    const tw = Math.ceil(ctx.measureText(txt).width);
    ctx.fillStyle = "#0B0D12";
    ctx.fillRect(10, 8, tw + 12, 16);
    ctx.strokeStyle = "#4D8BFF";
    ctx.strokeRect(10.5, 8.5, tw + 11, 15);
    ctx.fillStyle = "#F2F0E8";
    ctx.textAlign = "left";
    ctx.fillText(txt, 16, 19);
    ctx.restore();
  }

  function drawScanlinesAndVignette(ctx, width, height) {
    drawVignette(ctx);
  }

  function withCamera(ctx, cam, fn) {
    const cx = cam && typeof cam.x === "number" ? cam.x : W / 2;
    const cy = cam && typeof cam.y === "number" ? cam.y : H / 2;
    const z = clamp(cam && typeof cam.zoom === "number" ? cam.zoom : 1, 0.5, 2.2);
    ctx.save();
    ctx.translate(W / 2, H / 2);
    ctx.scale(z, z);
    ctx.translate(-cx, -cy);
    fn();
    ctx.restore();
  }

  function drawBackdrop(ctx, theme) {
    const th = Object.assign({}, DEFAULT_THEME, theme || {});
    const grad = ctx.createRadialGradient(W * 0.5, H * 0.45, 20, W * 0.5, H * 0.5, W * 0.72);
    grad.addColorStop(0, th.bg === DEFAULT_THEME.bg ? "#101929" : th.bg);
    grad.addColorStop(1, th.bg);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = th.grid;
    for (let gx = 16; gx < W; gx += 20) {
      for (let gy = 16; gy < H; gy += 20) {
        ctx.fillRect(gx, gy, 1, 1);
      }
    }
  }

  function drawVignette(ctx) {
    const vig = ctx.createRadialGradient(W / 2, H / 2, H * 0.42, W / 2, H / 2, W * 0.65);
    vig.addColorStop(0, "rgba(0,0,0,0)");
    vig.addColorStop(1, "rgba(0,0,0,0.28)");
    ctx.fillStyle = vig;
    ctx.fillRect(0, 0, W, H);
  }

  function drawStarPath(ctx, cx, cy, outerR, innerR, pts) {
    const n = pts || 5;
    ctx.beginPath();
    for (let i = 0; i < n * 2; i++) {
      const r = i % 2 === 0 ? outerR : innerR;
      const a = (i * Math.PI) / n - Math.PI / 2;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  function drawShapePath(ctx, cx, cy, r, shape) {
    if (shape === "star") {
      drawStarPath(ctx, cx, cy, r, r * 0.46, 5);
    } else if (shape === "circle") {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
    } else if (shape === "hex") {
      drawStarPath(ctx, cx, cy, r, r * 0.87, 6);
    } else if (shape === "diamond") {
      ctx.beginPath();
      ctx.moveTo(cx, cy - r);
      ctx.lineTo(cx + r, cy);
      ctx.lineTo(cx, cy + r);
      ctx.lineTo(cx - r, cy);
      ctx.closePath();
    } else if (shape === "triangle") {
      ctx.beginPath();
      ctx.moveTo(cx, cy - r);
      ctx.lineTo(cx + r * 0.92, cy + r * 0.8);
      ctx.lineTo(cx - r * 0.92, cy + r * 0.8);
      ctx.closePath();
    } else {
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") {
        ctx.roundRect(cx - r, cy - r, r * 2, r * 2, Math.max(2, r * 0.25));
      } else {
        ctx.rect(cx - r, cy - r, r * 2, r * 2);
      }
    }
  }

  function drawCapsule(ctx, x, y, w, h, opts) {
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(w) || !Number.isFinite(h)) return;
    const o = opts || {};
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? o.alpha : 1;
    ctx.fillStyle = o.fill || "#111827";
    ctx.strokeStyle = o.stroke || "#38BDF8";
    ctx.lineWidth = o.lineWidth || 1.6;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(x, y, w, h, o.radius || 9);
    } else {
      ctx.rect(x, y, w, h);
    }
    ctx.fill();
    ctx.stroke();
    if (o.label) {
      ctx.fillStyle = o.labelColor || "#E2E8F0";
      ctx.font = `700 9.5px ${UI_FONT}`;
      ctx.textAlign = "left";
      ctx.fillText(String(o.label), x + 9, y + 14.5, Math.max(20, w - 18));
    }
    ctx.restore();
  }

  function drawSocket(ctx, cx, cy, shape, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const s = o.scale && Number.isFinite(o.scale) ? o.scale : 1;
    const r = (o.radius || 10) * s;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = o.alpha;
    ctx.fillStyle = o.fill || "#0B1120";
    ctx.strokeStyle = o.stroke || "#94A3B8";
    ctx.lineWidth = 1.5;
    drawShapePath(ctx, cx, cy, r, shape);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawKeyPiece(ctx, cx, cy, shape, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const r = o.radius || 9;
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? o.alpha : 1;
    ctx.fillStyle = o.fill || "#10B981";
    ctx.strokeStyle = o.stroke || "#ECFDF5";
    ctx.lineWidth = 1.3;
    drawShapePath(ctx, cx, cy, r, shape);
    ctx.fill();
    ctx.stroke();
    if (o.label) {
      ctx.font = `700 8px ${MONO_FONT}`;
      ctx.fillStyle = o.labelColor || "#E2E8F0";
      ctx.textAlign = "center";
      ctx.fillText(String(o.label), cx, cy + r + 10, 76);
    }
    ctx.restore();
  }

  function drawPipe(ctx, x1, y1, x2, y2, opts) {
    if (![x1, y1, x2, y2].every(Number.isFinite)) return;
    const o = opts || {};
    const color = o.color || o.stroke || "#38BDF8";
    const pulse = typeof o.pulse === "number" ? o.pulse : (typeof o.flow === "number" && (o.active === undefined || o.active) ? o.flow : null);
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.strokeStyle = color;
    ctx.lineWidth = o.width || o.lineWidth || 2;
    if (o.dashed) ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.setLineDash([]);
    if (typeof pulse === "number" && Number.isFinite(pulse)) {
      const p = clamp(pulse, 0, 1);
      const px = lerp(x1, x2, p);
      const py = lerp(y1, y2, p);
      ctx.fillStyle = o.pulseColor || "#F8FAFC";
      ctx.beginPath();
      ctx.arc(px, py, 3, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawBadge(ctx, cx, cy, text, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const label = String(text || "");
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? clamp(o.alpha, 0, 1) : 1;
    ctx.font = `700 9px ${MONO_FONT}`;
    const tw = Math.ceil(ctx.measureText(label).width);
    const w = clamp(tw + 20, 56, o.maxWidth || 200);
    const h = 21;
    const bx = clamp(cx - w / 2, 6, W - w - 6);
    const by = clamp(cy - h / 2, 6, H - h - 6);
    ctx.fillStyle = o.fill || o.bg || "#0F172A";
    ctx.strokeStyle = o.stroke || o.border || "#38BDF8";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") ctx.roundRect(bx, by, w, h, 5);
    else ctx.rect(bx, by, w, h);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = o.fg || o.color || "#E0F2FE";
    ctx.textAlign = "center";
    ctx.fillText(label, bx + w / 2, by + 13.5, w - 12);
    ctx.restore();
  }

  function drawBrassTag(ctx, x, y, text, alphaOrOpts) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const isObj = typeof alphaOrOpts === "object" && alphaOrOpts !== null;
    const o = isObj ? alphaOrOpts : { alpha: alphaOrOpts };
    const label = String(text || "");
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? clamp(o.alpha, 0, 1) : 1;
    ctx.font = `700 9.5px ${MONO_FONT}`;
    const tw = Math.ceil(ctx.measureText(label).width);
    const w = clamp(tw + 24, 62, o.maxWidth || 200);
    const h = 22;
    const centered = o.align ? o.align === "center" : isObj;
    const rawX = centered ? x - w / 2 : x;
    const bx = clamp(rawX, 6, W - w - 6);
    const by = clamp(y, 6, H - h - 6);
    ctx.fillStyle = o.fill || o.bg || "#0C2A3E";
    ctx.strokeStyle = o.stroke || o.border || "#38BDF8";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") ctx.roundRect(bx, by, w, h, 5);
    else ctx.rect(bx, by, w, h);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = o.dotColor || o.stroke || "#38BDF8";
    ctx.beginPath();
    ctx.arc(bx + 8.5, by + h / 2, 2.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = o.fg || "#E0F2FE";
    ctx.textAlign = "left";
    ctx.fillText(label, bx + 15, by + 14.5, w - 21);
    ctx.restore();
  }

  function drawSparks(ctx, cx, cy, progress, colorOrOpts, seed) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy) || progress <= 0 || progress >= 1) return;
    const isObj = typeof colorOrOpts === "object" && colorOrOpts !== null;
    const color = (isObj ? colorOrOpts.color : colorOrOpts) || "#F59E0B";
    const count = (isObj && colorOrOpts.count) || 8;
    const maxDist = (isObj && colorOrOpts.radius) || 22;
    const rng = (isObj && typeof colorOrOpts.rng === "function") ? colorOrOpts.rng : createRNG(seed || 42);
    ctx.save();
    ctx.strokeStyle = color;
    ctx.globalAlpha = clamp(1 - progress, 0, 1);
    ctx.lineWidth = 1.6;
    for (let i = 0; i < count; i++) {
      const ang = (i / count) * Math.PI * 2 + (rng() - 0.5) * 0.45;
      const dist = (6 + rng() * (maxDist - 6)) * progress;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * dist * 0.48, cy + Math.sin(ang) * dist * 0.48);
      ctx.lineTo(cx + Math.cos(ang) * dist, cy + Math.sin(ang) * dist);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawCurvedArrow(ctx, x1, y1, x2, y2, opts) {
    if (![x1, y1, x2, y2].every(Number.isFinite)) return;
    const o = opts || {};
    const curve = typeof o.curve === "number" ? o.curve : -24;
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2 + curve;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.strokeStyle = o.color || o.stroke || "#38BDF8";
    ctx.lineWidth = o.width || 1.8;
    if (o.dashed) ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.quadraticCurveTo(mx, my, x2, y2);
    ctx.stroke();
    ctx.setLineDash([]);
    const ang = Math.atan2(y2 - my, x2 - mx);
    const hl = 5.5;
    ctx.fillStyle = o.color || o.stroke || "#38BDF8";
    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 - hl * Math.cos(ang - 0.5), y2 - hl * Math.sin(ang - 0.5));
    ctx.lineTo(x2 - hl * Math.cos(ang + 0.5), y2 - hl * Math.sin(ang + 0.5));
    ctx.closePath();
    ctx.fill();
    if (typeof o.pulse === "number") {
      const u = clamp(o.pulse, 0, 1), iv = 1 - u;
      const px = iv * iv * x1 + 2 * iv * u * mx + u * u * x2;
      const py = iv * iv * y1 + 2 * iv * u * my + u * u * y2;
      ctx.fillStyle = o.pulseColor || "#F8FAFC";
      ctx.beginPath();
      ctx.arc(px, py, 2.8, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawCoin(ctx, cx, cy, r, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const rad = r || 10;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.fillStyle = o.fill || "#F59E0B";
    ctx.strokeStyle = o.stroke || "#FDE68A";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    if (o.label) {
      ctx.fillStyle = o.fg || "#451A03";
      ctx.font = `700 ${Math.max(7, Math.round(rad * 0.72))}px ${MONO_FONT}`;
      ctx.textAlign = "center";
      ctx.fillText(String(o.label), cx, cy + rad * 0.25, rad * 1.8);
    }
    ctx.restore();
  }

  function drawPadlock(ctx, cx, cy, locked, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const s = o.scale || 1;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.translate(cx, cy);
    ctx.scale(s, s);
    ctx.strokeStyle = locked ? (o.ok || "#10B981") : (o.warn || "#F43F5E");
    ctx.lineWidth = 2.4;
    const lift = locked ? 0 : -5;
    ctx.beginPath();
    ctx.arc(0, -6 + lift, 7, Math.PI, 0);
    if (!locked) {
      ctx.moveTo(-7, -6 + lift);
      ctx.lineTo(-7, -1);
    }
    ctx.stroke();
    ctx.fillStyle = "#0F172A";
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") ctx.roundRect(-10, -2, 20, 16, 3);
    else ctx.rect(-10, -2, 20, 16);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = ctx.strokeStyle;
    ctx.beginPath();
    ctx.arc(0, 6, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawDial(ctx, cx, cy, r, angleRad, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const rad = r || 22;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.fillStyle = o.fill || "#0F172A";
    ctx.strokeStyle = o.stroke || "#38BDF8";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * (rad - 4), cy + Math.sin(a) * (rad - 4));
      ctx.lineTo(cx + Math.cos(a) * (rad - 1), cy + Math.sin(a) * (rad - 1));
      ctx.stroke();
    }
    ctx.strokeStyle = o.needle || "#F59E0B";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(angleRad || 0) * (rad - 5), cy + Math.sin(angleRad || 0) * (rad - 5));
    ctx.stroke();
    ctx.fillStyle = o.needle || "#F59E0B";
    ctx.beginPath();
    ctx.arc(cx, cy, 2.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawGear(ctx, cx, cy, r, angleRad, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const rad = r || 20;
    const teeth = Math.max(6, Math.min(20, o.teeth || 10));
    const outer = rad + (o.toothDepth || Math.max(3.5, rad * 0.18));
    const inner = rad - 1.5;
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.fillStyle = o.fill || "#162032";
    ctx.strokeStyle = o.stroke || "#38BDF8";
    ctx.lineWidth = o.lineWidth || 1.6;
    ctx.beginPath();
    for (let i = 0; i < teeth * 2; i++) {
      const a0 = (i / (teeth * 2)) * Math.PI * 2;
      const a1 = ((i + 0.65) / (teeth * 2)) * Math.PI * 2;
      const rr = i % 2 === 0 ? outer : inner;
      if (i === 0) ctx.moveTo(Math.cos(a0) * rr, Math.sin(a0) * rr);
      else ctx.lineTo(Math.cos(a0) * rr, Math.sin(a0) * rr);
      ctx.lineTo(Math.cos(a1) * rr, Math.sin(a1) * rr);
    }
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(0, 0, rad * 0.42, 0, Math.PI * 2);
    ctx.fillStyle = o.hubFill || "#0B1120";
    ctx.fill();
    ctx.stroke();
    if (o.pinned) {
      ctx.beginPath();
      ctx.arc(0, 0, rad * 0.22, 0, Math.PI * 2);
      ctx.fillStyle = o.pinColor || "#F59E0B";
      ctx.fill();
    }
    ctx.restore();
  }

  function drawScaleBeam(ctx, cx, cy, halfW, tiltRad, opts) {
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    const o = opts || {};
    const hw = halfW || 56;
    const tilt = clamp(Number(tiltRad) || 0, -0.45, 0.45);
    const stroke = o.stroke || "#94A3B8";
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    // Fulcrum triangle
    ctx.fillStyle = o.fulcrumFill || "#1E293B";
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(cx, cy + 2);
    ctx.lineTo(cx - 11, cy + 22);
    ctx.lineTo(cx + 11, cy + 22);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Tilted beam & hanging pans
    const lx = cx - Math.cos(tilt) * hw, ly = cy - Math.sin(tilt) * hw;
    const rx = cx + Math.cos(tilt) * hw, ry = cy + Math.sin(tilt) * hw;
    ctx.strokeStyle = o.beamColor || "#E2E8F0";
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(lx, ly);
    ctx.lineTo(rx, ry);
    ctx.stroke();
    ctx.fillStyle = o.pivotColor || "#F59E0B";
    ctx.beginPath();
    ctx.arc(cx, cy, 3.5, 0, Math.PI * 2);
    ctx.fill();
    [lx, rx].forEach((px, i) => {
      const py = i === 0 ? ly : ry;
      ctx.strokeStyle = stroke;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(px, py);
      ctx.lineTo(px - 10, py + 15);
      ctx.moveTo(px, py);
      ctx.lineTo(px + 10, py + 15);
      ctx.stroke();
      ctx.fillStyle = o.panFill || "#0F172A";
      ctx.fillRect(px - 13, py + 15, 26, 4);
      ctx.strokeRect(px - 13, py + 15, 26, 4);
    });
    ctx.restore();
  }

  function drawTank(ctx, x, y, w, h, fillRatio, opts) {
    if (![x, y, w, h].every(Number.isFinite)) return;
    const o = opts || {};
    const ratio = clamp(Number(fillRatio) || 0, 0, 1);
    const waveT = Number(o.waveT || 0);
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.fillStyle = o.bg || "rgba(15, 23, 42, 0.85)";
    ctx.strokeStyle = o.stroke || "#64748B";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") ctx.roundRect(x, y, w, h, 5);
    else ctx.rect(x, y, w, h);
    ctx.fill();
    if (ratio > 0.01) {
      ctx.save();
      ctx.clip();
      const fh = h * ratio;
      const topY = y + h - fh;
      ctx.fillStyle = o.liquidColor || "rgba(56, 189, 248, 0.48)";
      ctx.beginPath();
      ctx.moveTo(x, y + h);
      ctx.lineTo(x, topY);
      for (let sx = 0; sx <= w; sx += 8) {
        ctx.lineTo(x + sx, topY + Math.sin(sx * 0.14 + waveT * 4) * 2.2);
      }
      ctx.lineTo(x + w, y + h);
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = o.surfaceColor || "#7DD3FC";
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.restore();
    }
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") ctx.roundRect(x, y, w, h, 5);
    else ctx.rect(x, y, w, h);
    ctx.stroke();
    ctx.restore();
  }

  function drawChannel(ctx, points, opts) {
    if (!Array.isArray(points) || points.length < 2) return;
    const o = opts || {};
    ctx.save();
    if (o.alpha !== undefined) ctx.globalAlpha = clamp(o.alpha, 0, 1);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = o.wallColor || "#334155";
    ctx.lineWidth = (o.width || 8) + 3;
    ctx.beginPath();
    ctx.moveTo(points[0][0], points[0][1]);
    for (let i = 1; i < points.length; i++) ctx.lineTo(points[i][0], points[i][1]);
    ctx.stroke();
    ctx.strokeStyle = o.flowColor || "#0C4A6E";
    ctx.lineWidth = o.width || 8;
    ctx.stroke();
    if (typeof o.pulse === "number") {
      const count = o.drops || 3;
      const baseP = o.pulse;
      ctx.fillStyle = o.dropColor || "#7DD3FC";
      for (let d = 0; d < count; d++) {
        const u = ((baseP + d / count) % 1 + 1) % 1;
        const seg = Math.min(points.length - 2, Math.floor(u * (points.length - 1)));
        const localU = u * (points.length - 1) - seg;
        const px = lerp(points[seg][0], points[seg + 1][0], localU);
        const py = lerp(points[seg][1], points[seg + 1][1], localU);
        ctx.beginPath();
        ctx.arc(px, py, 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.restore();
  }

  function drawSafeHud(ctx, t, beats, theme) {
    const list = Array.isArray(beats) && beats.length ? beats : [{ label: "Scene", start: 0, end: 12, caption: "" }];
    const th = Object.assign({}, DEFAULT_THEME, theme || {});
    let idx = 0;
    for (let i = 0; i < list.length; i++) {
      if (t >= (list[i].start || 0)) idx = i;
    }
    const b = list[idx];
    const start = Number(b.start || 0);
    const end = Number(b.end || (start + 4));
    const mid = lerp(start, end, 0.42);
    const isPhaseTwo = t >= mid;

    ctx.save();
    const badgeTxt = String(b.label || "").trim();
    let bw = 0;
    if (badgeTxt) {
      ctx.font = `700 9.5px ${UI_FONT}`;
      bw = Math.min(308, ctx.measureText(badgeTxt).width + 18);
      ctx.fillStyle = th.hudBg;
      ctx.strokeStyle = th.accent;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") ctx.roundRect(10, 8, bw, 20, 4);
      else ctx.rect(10, 8, bw, 20);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = th.text;
      ctx.textAlign = "left";
      ctx.fillText(badgeTxt, 19, 21, bw - 18);
    }

    // Phase-2 revealed term badge (top-right, non-overlapping with beat badge)
    if (b.term && (isPhaseTwo || (!b.but && !b.so))) {
      ctx.font = `700 9px ${MONO_FONT}`;
      const termTxt = String(b.term).trim();
      const maxTw = W - 28 - bw;
      if (maxTw >= 64) {
        const tw = Math.min(maxTw, ctx.measureText(termTxt).width + 16);
        const tx = W - tw - 10;
        ctx.fillStyle = th.hudBg;
        ctx.strokeStyle = th.ok;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        if (typeof ctx.roundRect === "function") ctx.roundRect(tx, 8, tw, 20, 4);
        else ctx.rect(tx, 8, tw, 20);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = th.ok;
        ctx.textAlign = "center";
        ctx.fillText(termTxt, tx + tw / 2, 21, tw - 12);
      }
    }

    // Two-phase BUT -> SO caption pocket (or single caption fallback)
    let pocketText = "";
    let pocketColor = b.color || th.sky;
    if (b.but || b.so) {
      if (!isPhaseTwo && b.but) {
        pocketText = "BUT · " + String(b.but).trim();
        pocketColor = th.warn;
      } else {
        pocketText = "SO · " + String(b.so || b.caption || "").trim();
        pocketColor = th.ok;
      }
    } else if (b.caption) {
      pocketText = String(b.caption).trim();
    }

    if (pocketText) {
      ctx.font = `600 10px ${UI_FONT}`;
      const cw = Math.min(W - 20, ctx.measureText(pocketText).width + 24);
      const cx = Math.round((W - cw) / 2);
      const cy = H - 30;
      ctx.fillStyle = th.hudBg;
      ctx.strokeStyle = pocketColor;
      ctx.lineWidth = 1.25;
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") ctx.roundRect(cx, cy, cw, 22, 5);
      else ctx.rect(cx, cy, cw, 22);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = th.text;
      ctx.textAlign = "center";
      ctx.fillText(pocketText, W / 2, cy + 14.5, W - 36);
    }

    const totalEnd = Number((list[list.length - 1] && list[list.length - 1].end) || 12) || 12;
    ctx.fillStyle = "rgba(255,255,255,0.10)";
    ctx.fillRect(0, H - 3, W, 3);
    ctx.fillStyle = isPhaseTwo ? th.ok : th.accent;
    ctx.fillRect(0, H - 3, clamp(t / totalEnd, 0, 1) * W, 3);
    ctx.restore();
  }

  function createCinemaStage(container, opts) {
    const o = opts || {};
    const duration = Number(o.duration) > 0 ? Number(o.duration) : 12.0;
    const beats = Array.isArray(o.beats) ? o.beats : [];
    const meta = o.meta && typeof o.meta === "object" ? o.meta : {};
    const renderFn = typeof o.render === "function" ? o.render : function () {};

    container.innerHTML = "";
    const frame = document.createElement("div");
    frame.className = "cinema-frame";

    const canvas = document.createElement("canvas");
    canvas.width = W * DPR;
    canvas.height = H * DPR;
    canvas.className = "cinema-canvas";
    frame.appendChild(canvas);

    const chapBtns = [];
    if (beats.length) {
      const strip = document.createElement("div");
      strip.className = "chapter-strip";
      beats.forEach((b, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chap-btn";
        const span = document.createElement("span");
        span.textContent = b.label || `BEAT ${idx + 1}`;
        btn.appendChild(span);
        btn.addEventListener("click", () => {
          elapsed = Number(b.start || 0) + 0.02;
          lastNow = performance.now();
          lastSpokenBeat = -1;
          drawFrame();
        });
        strip.appendChild(btn);
        chapBtns.push(btn);
      });
      frame.appendChild(strip);
    }

    const bar = document.createElement("div");
    bar.className = "cinema-bar";

    const playBtn = document.createElement("button");
    playBtn.type = "button";
    playBtn.className = "hw-btn";
    playBtn.textContent = "Pause";
    bar.appendChild(playBtn);

    const restartBtn = document.createElement("button");
    restartBtn.type = "button";
    restartBtn.className = "hw-btn";
    restartBtn.textContent = "Restart";
    bar.appendChild(restartBtn);

    const narrateBtn = document.createElement("button");
    narrateBtn.type = "button";
    narrateBtn.className = "hw-btn";
    narrateBtn.setAttribute("aria-pressed", "false");
    narrateBtn.textContent = "🔇 Narrate";
    narrateBtn.title = "Toggle spoken narration (muted by default; Pocket TTS or Web Speech fallback)";
    bar.appendChild(narrateBtn);

    const volBox = document.createElement("label");
    volBox.className = "vol-box";
    volBox.title = "Adjust narration volume (0% to 100%)";
    const volLbl = document.createElement("span");
    volLbl.textContent = "Vol";
    const volSlider = document.createElement("input");
    volSlider.type = "range";
    volSlider.min = "0";
    volSlider.max = "100";
    volSlider.step = "1";
    volSlider.setAttribute("aria-label", "Narration volume (0-100%)");
    const volOut = document.createElement("span");
    volOut.className = "vol-pct";
    volBox.appendChild(volLbl);
    volBox.appendChild(volSlider);
    volBox.appendChild(volOut);
    bar.appendChild(volBox);

    const scrubBox = document.createElement("label");
    scrubBox.className = "scrub-box";
    const scrubLbl = document.createElement("span");
    scrubLbl.textContent = o.scrubberLabel || "Timeline";
    const scrubber = document.createElement("input");
    scrubber.type = "range";
    scrubber.min = "0";
    scrubber.max = "1000";
    scrubber.value = "0";
    const timeOut = document.createElement("span");
    timeOut.textContent = "0.0s";
    scrubBox.appendChild(scrubLbl);
    scrubBox.appendChild(scrubber);
    scrubBox.appendChild(timeOut);
    bar.appendChild(scrubBox);

    frame.appendChild(bar);
    container.appendChild(frame);

    const ctx = canvas.getContext("2d");
    let playing = true;
    let destroyed = false;
    let narrating = false;
    let speechBusy = false;
    let speechGen = 0;
    let speechSafetyTimer = 0;
    let audioManifest = null;
    let audioPromise = null;
    let manifestLoaded = false;
    let currentAudio = null;
    let lastSpokenBeat = -1;
    const VOL_STORAGE_KEY = "kb_show_volume";
    let volumePct = 100;
    try {
      const savedVol = global.localStorage && global.localStorage.getItem(VOL_STORAGE_KEY);
      if (savedVol !== null && savedVol !== "") {
        const parsed = Number(savedVol);
        if (Number.isFinite(parsed)) volumePct = Math.round(clamp(parsed, 0, 100));
      }
    } catch (_) {}

    function applyVolume(pct) {
      const n = Number(pct);
      volumePct = Number.isFinite(n) ? Math.round(clamp(n, 0, 100)) : volumePct;
      volSlider.value = String(volumePct);
      volOut.textContent = `${volumePct}%`;
      if (currentAudio) {
        try { currentAudio.volume = volumePct / 100; } catch (_) {}
      }
      try {
        if (global.localStorage) global.localStorage.setItem(VOL_STORAGE_KEY, String(volumePct));
      } catch (_) {}
      return volumePct;
    }
    applyVolume(volumePct);
    volSlider.addEventListener("input", () => applyVolume(volSlider.value));
    volSlider.addEventListener("change", () => applyVolume(volSlider.value));
    let elapsed = 0;
    let liveTime = 0;
    let lastNow = performance.now();
    let rafId = 0;

    function clearSpeechSafety() {
      if (speechSafetyTimer) {
        clearTimeout(speechSafetyTimer);
        speechSafetyTimer = 0;
      }
    }

    function stopSpeech() {
      speechGen++;
      clearSpeechSafety();
      speechBusy = false;
      if (currentAudio) {
        try {
          currentAudio.onended = null;
          currentAudio.onerror = null;
          currentAudio.pause();
        } catch (_) {}
        currentAudio = null;
      }
      if (global.speechSynthesis && typeof global.speechSynthesis.cancel === "function") {
        try { global.speechSynthesis.cancel(); } catch (_) {}
      }
    }

    function loadManifestOnce() {
      if (audioPromise) return audioPromise;
      if (!meta.project || !meta.slug || typeof global.fetch !== "function") {
        manifestLoaded = true;
        audioPromise = Promise.resolve(null);
        return audioPromise;
      }
      const url = `/api/doc/audio?project=${encodeURIComponent(meta.project)}&slug=${encodeURIComponent(meta.slug)}&file=manifest.json`;
      audioPromise = global.fetch(url)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => { audioManifest = data; manifestLoaded = true; return data; })
        .catch(() => { manifestLoaded = true; return null; });
      return audioPromise;
    }

    function speakBeat(idx) {
      if (!narrating || destroyed || idx < 0 || idx >= beats.length) return;
      const b = beats[idx] || {};
      const mBeat = audioManifest && Array.isArray(audioManifest.beats)
        ? audioManifest.beats.find((x) => x.index === idx)
        : null;
      stopSpeech();
      const myGen = ++speechGen;
      const finishSpeech = () => {
        if (myGen !== speechGen) return;
        clearSpeechSafety();
        speechBusy = false;
      };
      if (mBeat && mBeat.file && meta.project && meta.slug && typeof Audio === "function") {
        const src = `/api/doc/audio?project=${encodeURIComponent(meta.project)}&slug=${encodeURIComponent(meta.slug)}&file=${encodeURIComponent(mBeat.file)}`;
        speechBusy = true;
        currentAudio = new Audio(src);
        currentAudio.volume = volumePct / 100;
        currentAudio.onended = finishSpeech;
        currentAudio.onerror = finishSpeech;
        const maxMs = clamp(Math.round(((Number(mBeat.duration_s) || 10) + 4) * 1000), 5000, 20000);
        speechSafetyTimer = global.setTimeout(finishSpeech, maxMs);
        const playRes = currentAudio.play();
        if (playRes && typeof playRes.catch === "function") playRes.catch(finishSpeech);
        return;
      }
      const text = String(b.narration || (mBeat && mBeat.text) || b.so || b.caption || "").trim();
      if (text && global.speechSynthesis && typeof global.SpeechSynthesisUtterance === "function") {
        try {
          speechBusy = true;
          const utt = new global.SpeechSynthesisUtterance(text);
          utt.rate = 1.04;
          utt.volume = volumePct / 100;
          utt.onend = finishSpeech;
          utt.onerror = finishSpeech;
          const words = text.split(/\s+/).filter(Boolean).length;
          const estMs = clamp(Math.round((words / 1.8) * 1000) + 2500, 4000, 18000);
          speechSafetyTimer = global.setTimeout(finishSpeech, estMs);
          global.speechSynthesis.speak(utt);
        } catch (_) {
          finishSpeech();
        }
      }
    }

    function currentBeatIndex(t) {
      let idx = 0;
      for (let i = 0; i < beats.length; i++) {
        if (t >= Number(beats[i].start || 0)) idx = i;
      }
      return idx;
    }

    narrateBtn.addEventListener("click", () => {
      narrating = !narrating;
      narrateBtn.setAttribute("aria-pressed", narrating ? "true" : "false");
      narrateBtn.textContent = narrating ? "🔊 Narrate" : "🔇 Narrate";
      lastSpokenBeat = -1;
      if (narrating) {
        loadManifestOnce().then(() => {
          if (narrating && !destroyed) {
            const idx = currentBeatIndex(elapsed);
            lastSpokenBeat = idx;
            speakBeat(idx);
          }
        });
      } else {
        stopSpeech();
      }
    });

    playBtn.addEventListener("click", () => {
      playing = !playing;
      playBtn.textContent = playing ? "Pause" : "Play";
      lastNow = performance.now();
      if (!playing) stopSpeech();
    });
    restartBtn.addEventListener("click", () => {
      stopSpeech();
      elapsed = 0;
      playing = true;
      playBtn.textContent = "Pause";
      lastNow = performance.now();
      lastSpokenBeat = -1;
      drawFrame();
    });
    scrubber.addEventListener("input", () => {
      elapsed = (Number(scrubber.value) / 1000) * duration;
      playing = false;
      playBtn.textContent = "Play";
      lastNow = performance.now();
      stopSpeech();
      lastSpokenBeat = -1;
      drawFrame();
    });

    function onKey(e) {
      if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (e.code === "Space") { e.preventDefault(); playBtn.click(); }
      else if (e.key === "r" || e.key === "R") { stopSpeech(); elapsed = 0; lastNow = performance.now(); lastSpokenBeat = -1; drawFrame(); }
    }
    window.addEventListener("keydown", onKey);

    function drawFrame() {
      if (destroyed) return;
      ctx.save();
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = "high";
      renderFn(ctx, {
        t: elapsed,
        liveT: liveTime,
        duration,
        beats,
        meta,
        width: W,
        height: H,
        engine: api,
        snap,
        clamp,
        lerp,
        smoothstep,
        easeSpring,
        springMove,
        springTrack,
        springProgress,
        easeOutCubic,
        easeInQuad,
        stagger,
        breathe,
        boilStep,
        boilOffset,
        createRNG,
        ditherRect,
        drawCallout,
        drawHudCapsule,
        drawScanlinesAndVignette,
        withCamera,
        drawBackdrop,
        drawVignette,
        drawStarPath,
        drawCapsule,
        drawSocket,
        drawKeyPiece,
        drawPipe,
        drawBadge,
        drawBrassTag,
        drawSparks,
        drawCurvedArrow,
        drawCoin,
        drawPadlock,
        drawDial,
        drawGear,
        drawScaleBeam,
        drawTank,
        drawChannel,
        drawSafeHud,
      });
      ctx.restore();
      scrubber.value = String(Math.round((elapsed / duration) * 1000));
      timeOut.textContent = elapsed.toFixed(1) + "s";
      const curIdx = currentBeatIndex(elapsed);
      beats.forEach((b, i) => {
        if (chapBtns[i]) {
          chapBtns[i].classList.toggle("active", elapsed >= Number(b.start) && elapsed < Number(b.end || duration));
        }
      });
      if (narrating && manifestLoaded && curIdx !== lastSpokenBeat) {
        lastSpokenBeat = curIdx;
        speakBeat(curIdx);
      }
    }

    function loop(now) {
      if (destroyed) return;
      const dt = clamp((now - lastNow) / 1000, 0, 0.05);
      lastNow = now;
      if (playing) {
        liveTime += dt;
        const curIdx = currentBeatIndex(elapsed);
        const curEnd = Number((beats[curIdx] && beats[curIdx].end) || duration);
        if (narrating && speechBusy && beats.length) {
          // Audio-video sync gate: allow beat visuals to finish up to hold point, never cut off mid-sentence
          const holdPoint = Math.max(Number((beats[curIdx] && beats[curIdx].start) || 0) + 0.05, curEnd - 0.08);
          elapsed = clamp(Math.min(elapsed + dt, holdPoint), 0, duration);
        } else {
          const nextElapsed = (elapsed + dt) % duration;
          if (nextElapsed < elapsed) lastSpokenBeat = -1;
          elapsed = clamp(nextElapsed, 0, duration);
        }
      }
      drawFrame();
      rafId = requestAnimationFrame(loop);
    }
    rafId = requestAnimationFrame(loop);

    return {
      canvas,
      ctx,
      destroy() {
        destroyed = true;
        stopSpeech();
        if (rafId) cancelAnimationFrame(rafId);
        window.removeEventListener("keydown", onKey);
        container.innerHTML = "";
      },
      seek(sec) { stopSpeech(); elapsed = clamp(Number(sec) || 0, 0, duration); lastSpokenBeat = -1; drawFrame(); },
      play() { playing = true; playBtn.textContent = "Pause"; lastNow = performance.now(); },
      pause() { playing = false; playBtn.textContent = "Play"; stopSpeech(); },
      isSpeechBusy() { return speechBusy; },
      isNarrating() { return narrating; },
      setVolume(pct) { return applyVolume(pct); },
      getVolume() { return volumePct; },
    };
  }

  function mount(container, opts) {
    return createCinemaStage(container, opts);
  }

  const api = {
    W, H, DPR, WIDTH, HEIGHT, BAYER_4X4, SPRING, PRESETS, DEFAULT_THEME,
    clamp, snap, lerp, smoothstep, easeSpring, springProgress, springMove, springTrack,
    easeOutCubic, easeInQuad, stagger, breathe, boilStep, boilOffset, createRNG,
    ditherRect, drawCallout, drawHudCapsule, drawScanlinesAndVignette,
    withCamera, drawBackdrop, drawVignette, drawStarPath, drawCapsule, drawSocket,
    drawKeyPiece, drawPipe, drawBadge, drawBrassTag, drawSparks,
    drawCurvedArrow, drawCoin, drawPadlock, drawDial, drawGear, drawScaleBeam,
    drawTank, drawChannel, drawSafeHud,
    createCinemaStage, mount,
  };

  global.CinemaEngine = api;
})(window);
