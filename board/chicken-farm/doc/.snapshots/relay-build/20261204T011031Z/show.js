export function mountShow(container, engine, meta) {
  const duration = 18.0;
  const beats = [
    {
      label: 'Stakes',
      start: 0,
      end: 2.4,
      caption: 'Three loose sources must become one self-contained farm.html crate',
      narration: "Shipping day! Three loose bins must become one sealed crate—that's farm.html."
    },
    {
      label: 'Stale Shortcut',
      start: 2.4,
      end: 4.8,
      caption: 'Skipping the build leaves V1.1.0 controls out of the bundle',
      narration: 'Just slapping a sticker on an old crate leaves new controls behind.'
    },
    {
      label: 'Packing Press',
      start: 4.8,
      end: 7.4,
      caption: 'build.mjs splices app.html, game.css, and game.js into farm.html',
      narration: "The Packing Press splices all three source bins together—that's build.mjs."
    },
    {
      label: 'Realm Mismatch',
      start: 7.4,
      end: 10.0,
      caption: 'Raw objects across isolated VM realms fail strict equality checks',
      narration: 'Comparing raw clocks across two separate booths—those are VM realms—trips a false alarm.'
    },
    {
      label: 'Label Audit',
      start: 10.0,
      end: 12.6,
      caption: 'verify.mjs confirms all V1.1.0 DOM IDs and bundle markers exist',
      narration: "First, the Inspector checks every V1.1.0 label inside the crate—that's verify.mjs."
    },
    {
      label: 'Snapshot Match',
      start: 12.6,
      end: 15.4,
      caption: 'JSON snapshots normalize cross-realm state to prove deterministic replay',
      narration: 'Then twin booths snap flat Polaroid strips—those are JSON snapshots—proving identical runs.'
    },
    {
      label: 'Verified Ship',
      start: 15.4,
      end: 18.0,
      caption: 'Bundle intact, controls present, and determinism verified',
      narration: 'Bundle built, controls checked, and snapshots matched—now farm.html is safe to ship!'
    }
  ];

  const rng = engine.createRNG(107);
  const woodKnots = Array.from({ length: 10 }, () => ({
    x: 20 + rng() * 440,
    y: 45 + rng() * 110,
    w: 18 + rng() * 24
  }));

  const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
  const lerp = (a, b, p) => a + (b - a) * p;
  const beatP = (t, s, e) => clamp01((t - s) / (e - s));

  function rr(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function drawPill(ctx, cx, cy, text, bg, fg, border) {
    ctx.save();
    ctx.font = 'bold 8.5px system-ui, -apple-system, sans-serif';
    const padX = 6;
    const w = ctx.measureText(text).width + padX * 2;
    const h = 15;
    rr(ctx, cx - w / 2, cy - h / 2, w, h, 7.5);
    ctx.fillStyle = bg;
    ctx.fill();
    if (border) {
      ctx.strokeStyle = border;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    ctx.fillStyle = fg;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, cx, cy + 0.5);
    ctx.restore();
  }

  function drawCallout(ctx, bx, by, text, targets, accent) {
    ctx.save();
    ctx.font = 'bold 9.5px system-ui, -apple-system, sans-serif';
    const w = ctx.measureText(text).width + 16;
    const h = 19;
    const boxX = bx - w / 2;
    const boxY = by - h / 2;

    for (let i = 0; i < targets.length; i++) {
      const tgt = targets[i];
      ctx.beginPath();
      ctx.moveTo(bx, by + (tgt.y >= by ? h / 2 : -h / 2));
      ctx.lineTo(tgt.x, tgt.y);
      ctx.strokeStyle = accent;
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(tgt.x, tgt.y, 3.2, 0, Math.PI * 2);
      ctx.fillStyle = accent;
      ctx.fill();
    }

    rr(ctx, boxX, boxY, w, h, 9.5);
    ctx.fillStyle = '#fffbeb';
    ctx.fill();
    ctx.strokeStyle = accent;
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = '#78350f';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, bx, by + 0.5);
    ctx.restore();
  }

  function drawBackdrop(ctx, liveT) {
    const sky = ctx.createLinearGradient(0, 0, 0, 270);
    sky.addColorStop(0, '#bae6fd');
    sky.addColorStop(0.55, '#fef3c7');
    sky.addColorStop(1, '#fde68a');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, 480, 270);

    // Open barn door light on right
    ctx.fillStyle = '#e0f2fe';
    ctx.fillRect(350, 32, 130, 155);
    ctx.fillStyle = '#a7f3d0';
    ctx.fillRect(350, 155, 130, 32);

    // Shed wooden back wall
    ctx.fillStyle = '#d97706';
    ctx.fillRect(0, 0, 355, 185);
    ctx.fillStyle = '#b45309';
    for (let y = 32; y < 185; y += 26) {
      ctx.fillRect(0, y, 355, 2);
    }
    ctx.fillStyle = 'rgba(120, 53, 15, 0.22)';
    for (let i = 0; i < woodKnots.length; i++) {
      const k = woodKnots[i];
      if (k.x < 330) {
        ctx.fillRect(k.x, k.y, k.w, 2);
      }
    }

    // Sunbeams from loading dock
    ctx.save();
    ctx.globalAlpha = 0.16 + 0.04 * Math.sin(liveT * 1.4);
    ctx.fillStyle = '#fef08a';
    ctx.beginPath();
    ctx.moveTo(355, 34);
    ctx.lineTo(480, 34);
    ctx.lineTo(480, 195);
    ctx.lineTo(295, 195);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Floor & conveyor bench
    ctx.fillStyle = '#78350f';
    ctx.fillRect(0, 185, 480, 85);
    ctx.fillStyle = '#92400e';
    ctx.fillRect(0, 185, 480, 7);
  }

  function drawConveyor(ctx, liveT, moving) {
    ctx.save();
    ctx.fillStyle = '#475569';
    rr(ctx, 26, 178, 342, 14, 5);
    ctx.fill();
    ctx.fillStyle = '#64748b';
    const offset = moving ? (liveT * 28) % 18 : 0;
    for (let x = 34 + offset; x < 360; x += 18) {
      ctx.beginPath();
      ctx.arc(x, 185, 3.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawBin(ctx, x, y, title, sub, color, kind, bob) {
    ctx.save();
    ctx.translate(x, y + bob);
    rr(ctx, -25, -20, 50, 38, 6);
    ctx.fillStyle = '#fefce8';
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.stroke();

    // Colored bin rim
    rr(ctx, -27, -24, 54, 9, 4);
    ctx.fillStyle = color;
    ctx.fill();

    // Icon inside bin
    if (kind === 'html') {
      ctx.fillStyle = '#2563eb';
      ctx.fillRect(-11, -9, 22, 16);
      ctx.fillStyle = '#dbeafe';
      ctx.fillRect(-8, -6, 16, 3);
      ctx.fillRect(-8, -1, 10, 3);
    } else if (kind === 'css') {
      ctx.fillStyle = '#ec4899';
      ctx.beginPath();
      ctx.arc(-4, -1, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#f59e0b';
      ctx.beginPath();
      ctx.arc(5, 1, 5, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.strokeStyle = '#059669';
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(0, -1, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(0, -1);
      ctx.lineTo(0, -5);
      ctx.moveTo(0, -1);
      ctx.lineTo(4, 1);
      ctx.stroke();
    }
    ctx.restore();
    drawPill(ctx, x, y + 27 + bob, title + ' · ' + sub, '#ffffff', '#1e293b', color);
  }

  function drawCrate(ctx, x, y, opts) {
    const w = opts.w || 66;
    const h = opts.h || 50;
    ctx.save();
    ctx.translate(x, y);

    if (opts.highlight) {
      ctx.save();
      rr(ctx, -w / 2 - 5, -h / 2 - 5, w + 10, h + 10, 9);
      ctx.strokeStyle = '#f59e0b';
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.restore();
    }

    rr(ctx, -w / 2, -h / 2, w, h, 5);
    ctx.fillStyle = opts.sealed ? '#f59e0b' : '#fde68a';
    ctx.fill();
    ctx.strokeStyle = '#92400e';
    ctx.lineWidth = 2.2;
    ctx.stroke();

    // Crate slats
    ctx.strokeStyle = '#b45309';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(-w / 2 + 4, -h / 4);
    ctx.lineTo(w / 2 - 4, -h / 4);
    ctx.moveTo(-w / 2 + 4, h / 4);
    ctx.lineTo(w / 2 - 4, h / 4);
    ctx.stroke();

    if (opts.missingSlots) {
      const labels = ['Weather', 'Gold Egg', 'Feeder'];
      for (let i = 0; i < 3; i++) {
        const sx = -21 + i * 21;
        ctx.strokeStyle = '#ef4444';
        ctx.setLineDash([3, 2]);
        ctx.strokeRect(sx - 8, -8, 16, 16);
        ctx.setLineDash([]);
        ctx.fillStyle = '#b91c1c';
        ctx.font = 'bold 6px system-ui, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(labels[i], sx, 16);
      }
    }

    if (opts.sticker) {
      ctx.save();
      ctx.rotate(-0.14);
      rr(ctx, -18, -22, 36, 13, 3);
      ctx.fillStyle = '#fef08a';
      ctx.fill();
      ctx.strokeStyle = '#dc2626';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.fillStyle = '#b91c1c';
      ctx.font = 'bold 7.5px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('V1.1.0', 0, -15.5);
      ctx.restore();
    }

    if (opts.verified) {
      ctx.save();
      ctx.rotate(-0.1);
      rr(ctx, -23, -10, 46, 17, 3);
      ctx.fillStyle = '#dcfce7';
      ctx.fill();
      ctx.strokeStyle = '#15803d';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = '#15803d';
      ctx.font = 'bold 8.5px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('VERIFIED', 0, -1.5);
      ctx.restore();
    }
    ctx.restore();
  }

  function drawPress(ctx, x, y, down01, highlighted) {
    ctx.save();
    // Press frame
    ctx.fillStyle = '#334155';
    ctx.fillRect(x - 42, y - 54, 8, 92);
    ctx.fillRect(x + 34, y - 54, 8, 92);
    rr(ctx, x - 48, y - 62, 96, 14, 4);
    ctx.fillStyle = '#1e293b';
    ctx.fill();

    // Hydraulic piston & stamp head
    const headY = lerp(y - 36, y - 6, down01);
    ctx.fillStyle = '#94a3b8';
    ctx.fillRect(x - 7, y - 48, 14, headY - (y - 48));

    rr(ctx, x - 34, headY, 68, 18, 4);
    ctx.fillStyle = highlighted ? '#f59e0b' : '#475569';
    ctx.fill();
    ctx.strokeStyle = highlighted ? '#fef08a' : '#0f172a';
    ctx.lineWidth = highlighted ? 2.5 : 1.5;
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 8px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('PACKING PRESS', x, headY + 9);
    ctx.restore();
  }

  function drawTruck(ctx, x, y, liveT) {
    ctx.save();
    const rumble = engine.boilOffset(liveT, 9, 0.7);
    ctx.translate(x, y + rumble);
    // Cargo bed
    rr(ctx, -38, -42, 62, 42, 4);
    ctx.fillStyle = '#e2e8f0';
    ctx.fill();
    ctx.strokeStyle = '#475569';
    ctx.lineWidth = 2;
    ctx.stroke();
    // Cab
    rr(ctx, 22, -28, 28, 28, 5);
    ctx.fillStyle = '#ef4444';
    ctx.fill();
    ctx.strokeStyle = '#991b1b';
    ctx.stroke();
    ctx.fillStyle = '#bae6fd';
    rr(ctx, 28, -23, 16, 12, 2);
    ctx.fill();
    // Wheels
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.arc(-18, 2, 8, 0, Math.PI * 2);
    ctx.arc(34, 2, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawBooth(ctx, x, y, name, clockAngle, hexWrapper, highlighted) {
    ctx.save();
    rr(ctx, x - 44, y - 48, 88, 84, 8);
    ctx.fillStyle = '#e2e8f0';
    ctx.fill();
    ctx.strokeStyle = highlighted ? '#f59e0b' : '#334155';
    ctx.lineWidth = highlighted ? 3 : 2;
    ctx.stroke();

    // Window
    rr(ctx, x - 34, y - 34, 68, 48, 5);
    ctx.fillStyle = '#0f172a';
    ctx.fill();

    // Wrapper frame (square vs hex to show realm prototype difference)
    ctx.strokeStyle = hexWrapper ? '#38bdf8' : '#a78bfa';
    ctx.lineWidth = 2;
    if (hexWrapper) {
      ctx.beginPath();
      for (let i = 0; i < 6; i++) {
        const a = (i * Math.PI) / 3;
        const px = x + Math.cos(a) * 19;
        const py = y - 10 + Math.sin(a) * 19;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();
    } else {
      ctx.strokeRect(x - 18, y - 28, 36, 36);
    }

    // Clock inside wrapper
    ctx.fillStyle = '#fefce8';
    ctx.beginPath();
    ctx.arc(x, y - 10, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#0f172a';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(x, y - 10);
    ctx.lineTo(x + Math.cos(clockAngle) * 8, y - 10 + Math.sin(clockAngle) * 8);
    ctx.stroke();

    ctx.fillStyle = '#1e293b';
    ctx.font = 'bold 8px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(name, x, y + 27);
    ctx.restore();
  }

  function drawInspector(ctx, x, y, checks, highlighted) {
    ctx.save();
    if (highlighted) {
      ctx.beginPath();
      ctx.arc(x, y - 14, 34, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(245, 158, 11, 0.22)';
      ctx.fill();
      ctx.strokeStyle = '#f59e0b';
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }
    // Body
    rr(ctx, x - 14, y - 12, 28, 36, 7);
    ctx.fillStyle = '#0284c7';
    ctx.fill();
    // Head & cap
    ctx.fillStyle = '#fde68a';
    ctx.beginPath();
    ctx.arc(x, y - 24, 11, 0, Math.PI * 2);
    ctx.fill();
    rr(ctx, x - 12, y - 36, 24, 7, 3);
    ctx.fillStyle = '#0369a1';
    ctx.fill();

    // Clipboard
    rr(ctx, x + 10, y - 14, 24, 30, 3);
    ctx.fillStyle = '#ffffff';
    ctx.fill();
    ctx.strokeStyle = '#475569';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = '#16a34a';
    ctx.font = 'bold 7.5px system-ui, sans-serif';
    ctx.textAlign = 'left';
    const items = ['Weather', 'Egg', 'Feeder'];
    for (let i = 0; i < 3; i++) {
      const done = i < checks;
      ctx.fillStyle = done ? '#16a34a' : '#94a3b8';
      ctx.fillText((done ? '✓ ' : '· ') + items[i], x + 13, y - 4 + i * 8);
    }
    ctx.restore();
  }

  function drawPolaroid(ctx, x, y, highlighted) {
    ctx.save();
    rr(ctx, x - 34, y - 24, 68, 52, 4);
    ctx.fillStyle = '#ffffff';
    ctx.fill();
    ctx.strokeStyle = highlighted ? '#f59e0b' : '#475569';
    ctx.lineWidth = highlighted ? 2.5 : 1.5;
    ctx.stroke();

    ctx.fillStyle = '#0f172a';
    ctx.fillRect(x - 28, y - 19, 56, 30);
    ctx.fillStyle = '#4ade80';
    ctx.font = 'bold 7px monospace';
    ctx.textAlign = 'left';
    ctx.fillText('sun: true', x - 24, y - 9);
    ctx.fillText('eggs: 3', x - 24, y + 0);
    ctx.fillText('feed: ON', x - 24, y + 9);

    ctx.fillStyle = '#334155';
    ctx.font = 'bold 7.5px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('JSON SNAPSHOT', x, y + 21);
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      drawBackdrop(ctx, liveT);

      let camX = 240;
      let camY = 135;
      let zoom = 1;

      if (t >= 2.4 && t < 4.8) {
        const p = engine.easeSpring(beatP(t, 2.4, 3.2));
        camX = lerp(240, 226, p);
        camY = lerp(135, 140, p);
        zoom = lerp(1, 1.16, p);
      } else if (t >= 4.8 && t < 7.4) {
        const p = engine.easeSpring(beatP(t, 4.8, 5.5));
        camX = lerp(226, 232, p);
        camY = lerp(140, 134, p);
        zoom = lerp(1.16, 1.08, p);
      } else if (t >= 7.4 && t < 10.0) {
        camX = 240;
        camY = 132;
        zoom = 1.06;
      } else if (t >= 10.0 && t < 12.6) {
        camX = 234;
        camY = 138;
        zoom = 1.12;
      } else if (t >= 12.6 && t < 15.4) {
        camX = 240;
        camY = 136;
        zoom = 1.08;
      } else if (t >= 15.4) {
        const p = engine.easeSpring(beatP(t, 15.4, 16.4));
        camX = lerp(240, 265, p);
        camY = 136;
        zoom = lerp(1.08, 1.0, p);
      }

      engine.withCamera(ctx, { x: camX, y: camY, zoom }, () => {
        // Beat 0: Stakes
        if (t < 2.4) {
          drawConveyor(ctx, liveT, true);
          const bob = Math.sin(liveT * 3) * 1.8;
          drawBin(ctx, 74, 128, 'Blueprint', 'app.html', '#2563eb', 'html', bob);
          drawBin(ctx, 138, 128, 'Trim', 'game.css', '#db2777', 'css', -bob);
          drawBin(ctx, 202, 128, 'Clockwork', 'game.js', '#059669', 'js', bob);
          drawCrate(ctx, 304, 152, { sealed: false, highlight: true });
          drawTruck(ctx, 418, 174, liveT);
          drawCallout(ctx, 304, 86, "that's farm.html", [{ x: 304, y: 124 }], '#f59e0b');
        }
        // Beat 1: Stale Shortcut
        else if (t < 4.8) {
          const p = beatP(t, 2.4, 4.8);
          drawConveyor(ctx, liveT, false);
          drawCrate(ctx, 224, 152, { sealed: false, missingSlots: true, sticker: p > 0.25 });
          drawPill(ctx, 224, 196, 'Old Crate (Unbuilt)', '#fee2e2', '#991b1b', '#ef4444');
          if (p < 0.55) {
            const handY = lerp(74, 124, engine.easeSpring(clamp01(p * 2.2)));
            ctx.fillStyle = '#fbbf24';
            rr(ctx, 212, handY - 22, 24, 16, 6);
            ctx.fill();
          }
          drawTruck(ctx, 418, 174, liveT);
        }
        // Beat 2: Packing Press
        else if (t < 7.4) {
          const p = beatP(t, 4.8, 7.4);
          drawConveyor(ctx, liveT, p < 0.35 || p > 0.72);
          const mergeP = engine.easeSpring(clamp01(p / 0.45));
          const pressDown = p < 0.35 ? 0 : p < 0.68 ? engine.easeSpring((p - 0.35) / 0.33) : 1 - engine.easeSpring((p - 0.68) / 0.32);
          if (mergeP < 0.95) {
            drawBin(ctx, lerp(74, 220, mergeP), lerp(128, 150, mergeP), 'Blueprint', 'app.html', '#2563eb', 'html', 0);
            drawBin(ctx, lerp(138, 220, mergeP), lerp(128, 150, mergeP), 'Trim', 'game.css', '#db2777', 'css', 0);
            drawBin(ctx, lerp(202, 220, mergeP), lerp(128, 150, mergeP), 'Clockwork', 'game.js', '#059669', 'js', 0);
          }
          drawCrate(ctx, 220, 152, { sealed: p > 0.52 });
          drawPress(ctx, 220, 114, pressDown, true);
          drawCallout(ctx, 338, 76, "that's build.mjs", [{ x: 256, y: 108 }], '#f59e0b');
          if (p > 0.55) {
            drawPill(ctx, 220, 198, 'Sealed Crate · farm.html', '#fef3c7', '#78350f', '#f59e0b');
          }
        }
        // Beat 3: Realm Mismatch
        else if (t < 10.0) {
          const p = beatP(t, 7.4, 10.0);
          const angle = liveT * 3.2;
          drawBooth(ctx, 136, 134, 'Booth A', angle, false, true);
          drawBooth(ctx, 344, 134, 'Booth B', angle, true, true);

          // Red buzzer between booths
          const flash = Math.sin(liveT * 14) > 0;
          ctx.beginPath();
          ctx.arc(240, 134, 16, 0, Math.PI * 2);
          ctx.fillStyle = flash ? '#ef4444' : '#991b1b';
          ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 12px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('!=', 240, 134);

          drawCallout(ctx, 240, 68, 'those are VM realms', [
            { x: 162, y: 92 },
            { x: 318, y: 92 }
          ], '#f59e0b');
          if (p > 0.35) {
            drawPill(ctx, 240, 186, 'Prototype Mismatch!', '#fee2e2', '#991b1b', '#ef4444');
          }
        }
        // Beat 4: Label Audit
        else if (t < 12.6) {
          const p = beatP(t, 10.0, 12.6);
          drawConveyor(ctx, liveT, false);
          drawCrate(ctx, 166, 152, { sealed: true });
          drawPill(ctx, 166, 198, 'Sealed Crate · farm.html', '#fef3c7', '#78350f', '#f59e0b');
          const checks = Math.min(3, Math.floor(p * 3.6));
          drawInspector(ctx, 286, 154, checks, true);
          drawPill(ctx, 286, 198, '22/22 DOM IDs', '#dcfce7', '#166534', '#22c55e');
          drawCallout(ctx, 318, 78, "that's verify.mjs", [{ x: 286, y: 118 }], '#f59e0b');
        }
        // Beat 5: Snapshot Match
        else if (t < 15.4) {
          const p = beatP(t, 12.6, 15.4);
          const slide = engine.easeSpring(clamp01(p / 0.65));
          drawBooth(ctx, 112, 112, 'Booth A', 1.1, false, false);
          drawBooth(ctx, 368, 112, 'Booth B', 1.1, true, false);
          const lx = lerp(118, 194, slide);
          const rx = lerp(362, 286, slide);
          drawPolaroid(ctx, lx, 168, true);
          drawPolaroid(ctx, rx, 168, true);
          if (slide > 0.85) {
            drawPill(ctx, 240, 206, '=== EXACT MATCH', '#dcfce7', '#166534', '#22c55e');
          }
          drawCallout(ctx, 240, 74, 'those are JSON snapshots', [
            { x: lx, y: 142 },
            { x: rx, y: 142 }
          ], '#f59e0b');
        }
        // Beat 6: Verified Ship
        else {
          const p = beatP(t, 15.4, 18.0);
          const slide = engine.easeSpring(clamp01((p - 0.2) / 0.65));
          drawConveyor(ctx, liveT, true);
          // Green dock light
          ctx.beginPath();
          ctx.arc(336, 76, 10, 0, Math.PI * 2);
          ctx.fillStyle = '#22c55e';
          ctx.fill();
          ctx.strokeStyle = '#14532d';
          ctx.lineWidth = 2;
          ctx.stroke();

          drawInspector(ctx, 118, 154, 3, false);
          drawPill(ctx, 118, 198, 'Crate Inspector · verify.mjs', '#e0f2fe', '#075985', '#0284c7');

          const crateX = lerp(218, 404, slide);
          const crateY = lerp(152, 146, slide);
          drawTruck(ctx, 418, 174, liveT);
          drawCrate(ctx, crateX, crateY, { sealed: true, verified: true });
          drawPill(ctx, crateX, crateY + 38, 'Sealed Crate · farm.html', '#dcfce7', '#166534', '#22c55e');
        }
      });

      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
