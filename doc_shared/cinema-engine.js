/* doc_shared/cinema-engine.js — KanbanBoard v5.3.0 Clean-Room CinemaEngine v2 (with full v1 compat)
 *
 * Unified deterministic 480x270 widescreen canvas engine combining:
 *   - World-space camera rig (`withCamera`) for optional close-up zooms
 *   - Closed-form deterministic springs (`springMove` v1+v2 overloads), `stagger`, `breathe`, seeded `createRNG`, `boilOffset`
 *   - Physical-mechanism drawing primitives (capsules, star/hex/circle sockets, keys, brass tags, pipes, sparks)
 *   - Engine-owned Safe HUD & Auto-Clamped Caption Pocket (`drawSafeHud`) — zero overlap, zero clipping
 *   - Legacy v1 primitives (`ditherRect`, `drawCallout`, `drawHudCapsule`, `drawScanlinesAndVignette`, `createCinemaStage`)
 *   - Strict-CSP compliant: zero inline styles, zero non-deterministic RNG, zero wall-clock timers.
 */
(function (global) {
  "use strict";

  const W = 480;
  const H = 270;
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
    bg: "#070B12",
    grid: "#152033",
    accent: "#3B82F6",
    ok: "#10B981",
    warn: "#F59E0B",
    danger: "#F43F5E",
    sky: "#38BDF8",
    text: "#F8FAFC",
    muted: "#94A3B8",
    hudBg: "rgba(7, 11, 18, 0.92)",
  };

  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function snap(v) { return Math.round(v) | 0; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoothstep(e0, e1, x) {
    const t = clamp((x - e0) / (e1 - e0), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function easeOutCubic(u) { const c = clamp(u, 0, 1); return 1 - Math.pow(1 - c, 3); }
  function easeInQuad(u) { const c = clamp(u, 0, 1); return c * c; }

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
      : t - idx * (stepSec || 0.1);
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
    ctx.font = "bold 9px monospace";
    const tw = Math.ceil(ctx.measureText(text).width);
    const bx = snap(x), by = snap(y), bw = tw + 12, bh = 17;
    ctx.fillStyle = o.bg || "#0B0D12";
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = o.border || "#5EEAD4";
    ctx.lineWidth = 1;
    ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
    ctx.fillStyle = o.fg || "#F8FAFC";
    ctx.fillText(text, bx + 6, by + 11);
    ctx.restore();
  }

  function drawHudCapsule(ctx, beatIdx, totalBeats, label) {
    const txt = `BEAT ${beatIdx + 1}/${totalBeats} · ${label}`;
    ctx.font = "bold 9px monospace";
    const tw = Math.ceil(ctx.measureText(txt).width);
    ctx.fillStyle = "#0B0D12";
    ctx.fillRect(10, 8, tw + 12, 16);
    ctx.strokeStyle = "#4D8BFF";
    ctx.strokeRect(10.5, 8.5, tw + 11, 15);
    ctx.fillStyle = "#F2F0E8";
    ctx.fillText(txt, 16, 19);
  }

  function drawScanlinesAndVignette(ctx, width, height) {
    ctx.fillStyle = "rgba(0,0,0,0.13)";
    for (let y = 0; y < height; y += 3) ctx.fillRect(0, y, width, 1);
  }

  function withCamera(ctx, cam, fn) {
    const cx = cam && typeof cam.x === "number" ? cam.x : W / 2;
    const cy = cam && typeof cam.y === "number" ? cam.y : H / 2;
    const z = cam && typeof cam.zoom === "number" ? cam.zoom : 1;
    ctx.save();
    ctx.translate(W / 2, H / 2);
    ctx.scale(z, z);
    ctx.translate(-cx, -cy);
    fn();
    ctx.restore();
  }

  function drawBackdrop(ctx, theme) {
    const th = Object.assign({}, DEFAULT_THEME, theme || {});
    ctx.fillStyle = th.bg;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = th.grid;
    for (let gx = 12; gx < W; gx += 18) {
      for (let gy = 12; gy < H; gy += 18) {
        ctx.fillRect(gx, gy, 1.4, 1.4);
      }
    }
  }

  function drawVignette(ctx) {
    const vig = ctx.createRadialGradient(W / 2, H / 2, H * 0.38, W / 2, H / 2, W * 0.62);
    vig.addColorStop(0, "rgba(0,0,0,0)");
    vig.addColorStop(1, "rgba(0,0,0,0.34)");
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

  function drawCapsule(ctx, x, y, w, h, opts) {
    const o = opts || {};
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? o.alpha : 1;
    ctx.fillStyle = o.fill || "#111827";
    ctx.strokeStyle = o.stroke || "#38BDF8";
    ctx.lineWidth = o.lineWidth || 1.8;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(x, y, w, h, o.radius || 10);
    } else {
      ctx.rect(x, y, w, h);
    }
    ctx.fill();
    ctx.stroke();
    if (o.label) {
      ctx.fillStyle = o.labelColor || "#E2E8F0";
      ctx.font = "bold 9px monospace";
      ctx.textAlign = "left";
      ctx.fillText(String(o.label), x + 9, y + 14, w - 18);
    }
    ctx.restore();
  }

  function drawSocket(ctx, cx, cy, shape, opts) {
    const o = opts || {};
    const r = o.radius || 10;
    ctx.save();
    ctx.fillStyle = o.fill || "#0B1120";
    ctx.strokeStyle = o.stroke || "#94A3B8";
    ctx.lineWidth = 1.4;
    if (shape === "star") {
      drawStarPath(ctx, cx, cy, r, r * 0.46, 5);
    } else if (shape === "circle") {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
    } else if (shape === "hex") {
      drawStarPath(ctx, cx, cy, r, r * 0.87, 6);
    } else {
      ctx.beginPath();
      ctx.rect(cx - r, cy - r, r * 2, r * 2);
    }
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawKeyPiece(ctx, cx, cy, shape, opts) {
    const o = opts || {};
    const r = o.radius || 9;
    ctx.save();
    ctx.globalAlpha = o.alpha !== undefined ? o.alpha : 1;
    ctx.fillStyle = o.fill || "#10B981";
    ctx.strokeStyle = o.stroke || "#ECFDF5";
    ctx.lineWidth = 1.2;
    if (shape === "star") {
      drawStarPath(ctx, cx, cy, r, r * 0.46, 5);
    } else if (shape === "circle") {
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
    } else {
      ctx.beginPath();
      ctx.rect(cx - r, cy - r, r * 2, r * 2);
    }
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawPipe(ctx, x1, y1, x2, y2, opts) {
    const o = opts || {};
    ctx.save();
    ctx.strokeStyle = o.color || "#38BDF8";
    ctx.lineWidth = o.width || 2;
    if (o.dashed) ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.setLineDash([]);
    if (typeof o.pulse === "number") {
      const p = clamp(o.pulse, 0, 1);
      const px = lerp(x1, x2, p);
      const py = lerp(y1, y2, p);
      ctx.fillStyle = o.pulseColor || "#F8FAFC";
      ctx.beginPath();
      ctx.arc(px, py, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawBrassTag(ctx, x, y, text, alpha) {
    ctx.save();
    ctx.globalAlpha = alpha !== undefined ? alpha : 1;
    ctx.fillStyle = "#0C2A3E";
    ctx.strokeStyle = "#38BDF8";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(x, y, 78, 24, 5);
    } else {
      ctx.rect(x, y, 78, 24);
    }
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#38BDF8";
    ctx.beginPath();
    ctx.arc(x + 9, y + 12, 2.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#E0F2FE";
    ctx.font = "bold 10px monospace";
    ctx.textAlign = "left";
    ctx.fillText(String(text || ""), x + 17, y + 15.5, 56);
    ctx.restore();
  }

  function drawSparks(ctx, cx, cy, progress, color, seed) {
    if (progress <= 0 || progress >= 1) return;
    const rng = createRNG(seed || 42);
    ctx.save();
    for (let i = 0; i < 8; i++) {
      const ang = rng() * Math.PI * 2;
      const dist = (8 + rng() * 20) * progress;
      ctx.strokeStyle = color || "#F43F5E";
      ctx.globalAlpha = 1 - progress;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * dist * 0.55, cy + Math.sin(ang) * dist * 0.55);
      ctx.lineTo(cx + Math.cos(ang) * dist, cy + Math.sin(ang) * dist);
      ctx.stroke();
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
    const mid = (start + end) * 0.5;
    const isPhaseTwo = t >= mid;

    ctx.save();
    ctx.font = "bold 9.5px monospace";
    const badgeTxt = `BEAT ${idx + 1}/${list.length} · ${String(b.label || "").toUpperCase()}`;
    const bw = Math.min(270, ctx.measureText(badgeTxt).width + 18);
    ctx.fillStyle = th.hudBg;
    ctx.strokeStyle = th.accent;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(10, 9, bw, 20, 4);
    } else {
      ctx.rect(10, 9, bw, 20);
    }
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = th.text;
    ctx.textAlign = "left";
    ctx.fillText(badgeTxt, 19, 22, bw - 18);

    // Phase-2 revealed term badge (top-right, non-overlapping with top-left beat badge)
    if (b.term && (isPhaseTwo || (!b.but && !b.so))) {
      const termTxt = String(b.term).trim();
      const maxTw = Math.max(80, W - 26 - bw);
      const tw = Math.min(maxTw, ctx.measureText(termTxt).width + 16);
      const tx = W - tw - 10;
      ctx.fillStyle = th.hudBg;
      ctx.strokeStyle = th.ok;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") {
        ctx.roundRect(tx, 9, tw, 20, 4);
      } else {
        ctx.rect(tx, 9, tw, 20);
      }
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = th.ok;
      ctx.textAlign = "right";
      ctx.fillText(termTxt, W - 18, 22, tw - 16);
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
      ctx.font = "bold 9.5px monospace";
      const cw = Math.min(W - 20, ctx.measureText(pocketText).width + 20);
      const cx = Math.round((W - cw) / 2);
      const cy = H - 30;
      ctx.fillStyle = th.hudBg;
      ctx.strokeStyle = pocketColor;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      if (typeof ctx.roundRect === "function") {
        ctx.roundRect(cx, cy, cw, 21, 4);
      } else {
        ctx.rect(cx, cy, cw, 21);
      }
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = th.text;
      ctx.textAlign = "center";
      ctx.fillText(pocketText, W / 2, cy + 13.5, W - 32);
    }

    // Timeline hairline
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
    canvas.width = W;
    canvas.height = H;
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
    let audioManifest = null;
    let audioPromise = null;
    let currentAudio = null;
    let lastSpokenBeat = -1;
    let elapsed = 0;
    let lastNow = performance.now();
    let rafId = 0;

    function stopSpeech() {
      if (currentAudio) {
        try { currentAudio.pause(); } catch (_) {}
        currentAudio = null;
      }
      if (global.speechSynthesis && typeof global.speechSynthesis.cancel === "function") {
        try { global.speechSynthesis.cancel(); } catch (_) {}
      }
    }

    function loadManifestOnce() {
      if (audioPromise) return audioPromise;
      if (!meta.project || !meta.slug || typeof global.fetch !== "function") {
        audioPromise = Promise.resolve(null);
        return audioPromise;
      }
      const url = `/api/doc/audio?project=${encodeURIComponent(meta.project)}&slug=${encodeURIComponent(meta.slug)}&file=manifest.json`;
      audioPromise = global.fetch(url)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => { audioManifest = data; return data; })
        .catch(() => null);
      return audioPromise;
    }

    function speakBeat(idx) {
      if (!narrating || destroyed || idx < 0 || idx >= beats.length) return;
      const b = beats[idx] || {};
      const mBeat = audioManifest && Array.isArray(audioManifest.beats)
        ? audioManifest.beats.find((x) => x.index === idx)
        : null;
      stopSpeech();
      if (mBeat && mBeat.file && meta.project && meta.slug && typeof Audio === "function") {
        const src = `/api/doc/audio?project=${encodeURIComponent(meta.project)}&slug=${encodeURIComponent(meta.slug)}&file=${encodeURIComponent(mBeat.file)}`;
        currentAudio = new Audio(src);
        const playRes = currentAudio.play();
        if (playRes && typeof playRes.catch === "function") playRes.catch(() => {});
        return;
      }
      const text = String(b.narration || (mBeat && mBeat.text) || b.so || b.caption || "").trim();
      if (text && global.speechSynthesis && typeof global.SpeechSynthesisUtterance === "function") {
        try {
          const utt = new global.SpeechSynthesisUtterance(text);
          utt.rate = 1.03;
          global.speechSynthesis.speak(utt);
        } catch (_) {}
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
      drawFrame();
    });

    function onKey(e) {
      if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (e.code === "Space") { e.preventDefault(); playBtn.click(); }
      else if (e.key === "r" || e.key === "R") { elapsed = 0; lastNow = performance.now(); lastSpokenBeat = -1; drawFrame(); }
    }
    window.addEventListener("keydown", onKey);

    function drawFrame() {
      if (destroyed) return;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      renderFn(ctx, {
        t: elapsed,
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
        drawBrassTag,
        drawSparks,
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
      if (narrating && curIdx !== lastSpokenBeat) {
        lastSpokenBeat = curIdx;
        speakBeat(curIdx);
      }
    }

    function loop(now) {
      if (destroyed) return;
      const dt = Math.min(0.05, (now - lastNow) / 1000);
      lastNow = now;
      if (playing) {
        const nextElapsed = (elapsed + dt) % duration;
        if (nextElapsed < elapsed) lastSpokenBeat = -1;
        elapsed = nextElapsed;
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
      seek(sec) { elapsed = clamp(Number(sec) || 0, 0, duration); lastSpokenBeat = -1; drawFrame(); },
      play() { playing = true; playBtn.textContent = "Pause"; lastNow = performance.now(); },
      pause() { playing = false; playBtn.textContent = "Play"; stopSpeech(); },
    };
  }

  function mount(container, opts) {
    return createCinemaStage(container, opts);
  }

  const api = {
    W, H, WIDTH, HEIGHT, BAYER_4X4, SPRING, PRESETS, DEFAULT_THEME,
    clamp, snap, lerp, smoothstep, springProgress, springMove, springTrack,
    easeOutCubic, easeInQuad, stagger, breathe, boilStep, boilOffset, createRNG,
    ditherRect, drawCallout, drawHudCapsule, drawScanlinesAndVignette,
    withCamera, drawBackdrop, drawVignette, drawStarPath, drawCapsule, drawSocket,
    drawKeyPiece, drawPipe, drawBrassTag, drawSparks, drawSafeHud,
    createCinemaStage, mount,
  };

  global.CinemaEngine = api;
})(window);
