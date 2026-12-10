export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: 'Open in Stakes',
      start: 0,
      end: 2.4,
      caption: 'verify.mjs guards bundle and replay',
      narration: "Our bakery inspector needs every sealed box and recipe to match, that's verify.mjs."
    },
    {
      label: 'Recipe-Only Shortcut Fails',
      start: 2.4,
      end: 4.8,
      caption: 'Checking app.html alone misses farm.html',
      narration: "Checking only the open recipe sheet, that's app.html, misses a broken gift box."
    },
    {
      label: 'Both Files Verified',
      start: 4.8,
      end: 7.2,
      caption: '22 DOM IDs + 2 bundle markers',
      narration: "So she counts all twenty-two labels and seals on the sealed box, that's farm.html."
    },
    {
      label: 'Isolated Twin Domes',
      start: 7.2,
      end: 9.6,
      caption: 'Two stubbed node:vm realms',
      narration: 'Next, she tests two batter bowls inside separate glass domes, those are VM realms.'
    },
    {
      label: 'Five-Day Seeded Lockstep',
      start: 9.6,
      end: 12.0,
      caption: 'Same seed, feeder, 5 days',
      narration: 'Both domes use the same seed and run five days in exact lockstep.'
    },
    {
      label: 'Raw Plate Compare Fails',
      start: 12.0,
      end: 14.6,
      caption: 'Cross-realm prototype mismatch',
      narration: 'Comparing raw dome plates directly fails because each dome stamps its own tray.'
    },
    {
      label: 'Plain Cards Prove Match',
      start: 14.6,
      end: 17.2,
      caption: 'JSON.parse(JSON.stringify(v)) passes',
      narration: 'Copying both results onto plain paper cards, those are JSON snapshots, proves they match.'
    }
  ];

  const duration = 17.2;
  const rng = engine.createRNG(2026);
  const motes = Array.from({ length: 16 }, (_, i) => ({
    x: 40 + rng() * 400,
    y: 45 + rng() * 140,
    r: 1 + rng() * 1.4,
    phase: i * 0.55
  }));

  const camTargets = [
    { x: 240, y: 135, zoom: 1.0 },
    { x: 158, y: 142, zoom: 1.15 },
    { x: 164, y: 144, zoom: 1.16 },
    { x: 332, y: 140, zoom: 1.15 },
    { x: 344, y: 142, zoom: 1.16 },
    { x: 344, y: 146, zoom: 1.18 },
    { x: 344, y: 146, zoom: 1.18 }
  ];

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const lerp = (a, b, p) => a + (b - a) * p;

  function getBeatInfo(t) {
    for (let i = 0; i < beats.length; i++) {
      if (t < beats[i].end || i === beats.length - 1) {
        const b = beats[i];
        const p = clamp01((t - b.start) / Math.max(0.001, b.end - b.start));
        return { idx: i, p };
      }
    }
    return { idx: 0, p: 0 };
  }

  function getCamera(idx, p) {
    const prev = camTargets[Math.max(0, idx - 1)];
    const curr = camTargets[idx];
    const e = engine.easeSpring(clamp01(p / 0.35));
    return {
      x: lerp(prev.x, curr.x, e),
      y: lerp(prev.y, curr.y, e),
      zoom: lerp(prev.zoom, curr.zoom, e)
    };
  }

  function worldToScreen(wx, wy, cam) {
    return {
      x: 240 + (wx - cam.x) * cam.zoom,
      y: 135 + (wy - cam.y) * cam.zoom
    };
  }

  function isScreenSafe(sx, sy, halfW, halfH) {
    return sx - halfW >= 36 && sx + halfW <= 444 && sy - halfH >= 40 && sy + halfH <= 220;
  }

  function drawRoundRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function safeFillText(ctx, text, wx, wy, cam, align) {
    ctx.save();
    if (align) ctx.textAlign = align;
    const w = ctx.measureText(text).width;
    const s = worldToScreen(wx, wy, cam);
    const halfW = (w * cam.zoom) / 2 + 2;
    if (isScreenSafe(s.x, s.y, halfW, 7)) {
      ctx.fillText(text, wx, wy);
    }
    ctx.restore();
  }

  function drawPropLabel(ctx, text, wx, wy, cam) {
    ctx.save();
    ctx.font = '600 7.5px system-ui, -apple-system, sans-serif';
    const w = ctx.measureText(text).width + 10;
    const h = 13;
    const s = worldToScreen(wx, wy, cam);
    if (!isScreenSafe(s.x, s.y, (w * cam.zoom) / 2, (h * cam.zoom) / 2)) {
      ctx.restore();
      return;
    }
    ctx.fillStyle = 'rgba(28, 25, 23, 0.82)';
    drawRoundRect(ctx, wx - w / 2, wy - h / 2, w, h, 4);
    ctx.fill();
    ctx.fillStyle = '#fef3c7';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, wx, wy + 0.5);
    ctx.restore();
  }

  function drawCallout(ctx, text, screenTargets, boxCenterX, boxCenterY, accentColor) {
    ctx.save();
    ctx.font = '700 8.5px system-ui, -apple-system, sans-serif';
    const w = ctx.measureText(text).width + 14;
    const h = 17;
    const bx = Math.max(38 + w / 2, Math.min(442 - w / 2, boxCenterX));
    const by = Math.max(44 + h / 2, Math.min(212 - h / 2, boxCenterY));

    ctx.strokeStyle = accentColor;
    ctx.lineWidth = 1.6;
    for (let i = 0; i < screenTargets.length; i++) {
      const tg = screenTargets[i];
      ctx.beginPath();
      ctx.moveTo(bx, by + (tg.y > by ? h / 2 : -h / 2));
      ctx.lineTo(tg.x, tg.y);
      ctx.stroke();

      ctx.fillStyle = accentColor;
      ctx.beginPath();
      ctx.arc(tg.x, tg.y, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.fillStyle = '#1c1917';
    drawRoundRect(ctx, bx - w / 2, by - h / 2, w, h, 5);
    ctx.fill();
    ctx.strokeStyle = accentColor;
    ctx.lineWidth = 1.4;
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, bx, by + 0.5);
    ctx.restore();
  }

  function drawBackdrop(ctx, liveT) {
    const wallGrad = ctx.createLinearGradient(0, 0, 0, 185);
    wallGrad.addColorStop(0, '#fef7ec');
    wallGrad.addColorStop(1, '#f5e6cf');
    ctx.fillStyle = wallGrad;
    ctx.fillRect(0, 0, 480, 270);

    ctx.strokeStyle = 'rgba(214, 188, 154, 0.45)';
    ctx.lineWidth = 1;
    for (let x = 0; x <= 480; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, 168);
      ctx.stroke();
    }
    for (let y = 28; y <= 168; y += 28) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(480, y);
      ctx.stroke();
    }

    ctx.fillStyle = '#e7d2b5';
    ctx.fillRect(0, 168, 480, 102);
    ctx.fillStyle = '#c89b6e';
    ctx.fillRect(0, 168, 480, 6);

    ctx.fillStyle = 'rgba(255, 255, 255, 0.55)';
    for (let i = 0; i < motes.length; i++) {
      const m = motes[i];
      const my = m.y + Math.sin(liveT * 1.4 + m.phase) * 3;
      ctx.beginPath();
      ctx.arc(m.x, my, m.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawInspector(ctx, idx, p, liveT, cam) {
    const bx = engine.boilOffset(liveT, 11, 0.6);
    const by = engine.boilOffset(liveT, 23, 0.6);
    const ix = idx === 1 || idx === 2 ? 212 : idx >= 3 ? 255 : 235;
    const iy = 124 + Math.sin(liveT * 2.4) * 1.2;

    ctx.save();
    ctx.translate(ix + bx, iy + by);

    // Body / Apron
    ctx.fillStyle = '#334155';
    drawRoundRect(ctx, -16, 12, 32, 34, 8);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    drawRoundRect(ctx, -11, 14, 22, 32, 4);
    ctx.fill();

    // Head
    ctx.fillStyle = '#fed7aa';
    ctx.beginPath();
    ctx.arc(0, 0, 13, 0, Math.PI * 2);
    ctx.fill();

    // Chef hat
    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = '#cbd5e1';
    ctx.lineWidth = 1;
    drawRoundRect(ctx, -11, -18, 22, 10, 3);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(-6, -20, 6.5, 0, Math.PI * 2);
    ctx.arc(0, -22, 7.5, 0, Math.PI * 2);
    ctx.arc(6, -20, 6.5, 0, Math.PI * 2);
    ctx.fill();

    // Eyes
    const blink = Math.sin(liveT * 2.1) > 0.96;
    ctx.fillStyle = '#1e293b';
    if (blink) {
      ctx.fillRect(-6, -1, 4, 1.2);
      ctx.fillRect(2, -1, 4, 1.2);
    } else {
      ctx.beginPath();
      ctx.arc(-4.5, -1, 1.6, 0, Math.PI * 2);
      ctx.arc(4.5, -1, 1.6, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.beginPath();
    ctx.arc(0, 4, 3.2, 0.1 * Math.PI, 0.9 * Math.PI);
    ctx.strokeStyle = '#9a3412';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Clipboard
    const clipX = idx >= 3 ? 16 : -22;
    const clipY = 18 + Math.sin(liveT * 3) * 1;
    ctx.fillStyle = '#b45309';
    drawRoundRect(ctx, clipX - 9, clipY - 12, 18, 24, 2);
    ctx.fill();
    ctx.fillStyle = '#fefce8';
    ctx.fillRect(clipX - 7, clipY - 9, 14, 19);
    ctx.fillStyle = '#94a3b8';
    ctx.fillRect(clipX - 4, clipY - 13, 8, 3);
    ctx.fillStyle = '#22c55e';
    ctx.fillRect(clipX - 4, clipY - 4, 8, 2);
    ctx.fillRect(clipX - 4, clipY + 1, 8, 2);
    ctx.fillRect(clipX - 4, clipY + 6, 6, 2);

    ctx.restore();
    return { x: ix + (idx >= 3 ? 16 : -22), y: iy + 18 };
  }

  function drawRecipeSheet(ctx, idx, p, liveT, cam) {
    const rx = 98;
    const ry = 166;
    ctx.save();
    ctx.translate(rx, ry);

    if (idx === 1) {
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 2.5;
      drawRoundRect(ctx, -29, -21, 58, 42, 4);
      ctx.stroke();
    }

    ctx.fillStyle = 'rgba(0,0,0,0.1)';
    drawRoundRect(ctx, -25, -16, 52, 36, 3);
    ctx.fill();

    ctx.fillStyle = '#fffbeb';
    ctx.strokeStyle = '#d6d3d1';
    ctx.lineWidth = 1;
    drawRoundRect(ctx, -27, -18, 52, 36, 3);
    ctx.fill();
    ctx.stroke();

    // 22 tiny ingredient label ticks (11 per column or 22 dots)
    for (let i = 0; i < 22; i++) {
      const col = i % 2;
      const row = Math.floor(i / 2);
      const checked = idx >= 2 ? i < Math.floor(p * 22) + (idx > 2 ? 22 : 0) : idx === 1;
      ctx.fillStyle = checked ? '#16a34a' : '#cbd5e1';
      ctx.fillRect(-20 + col * 18, -12 + row * 2.5, 10, 1.5);
    }

    // OK stamp in Beat 1+
    if (idx >= 1) {
      const stampProg = idx === 1 ? engine.easeSpring(clamp01((p - 0.15) / 0.35)) : 1;
      ctx.save();
      ctx.translate(10, 6);
      ctx.scale(stampProg, stampProg);
      ctx.rotate(-0.18);
      ctx.strokeStyle = '#16a34a';
      ctx.lineWidth = 1.5;
      drawRoundRect(ctx, -10, -6, 20, 12, 2);
      ctx.stroke();
      ctx.font = '800 7px system-ui, sans-serif';
      ctx.fillStyle = '#16a34a';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('OK', 0, 0.5);
      ctx.restore();
    }

    ctx.restore();
    if (idx !== 1) {
      drawPropLabel(ctx, 'Recipe · app.html', rx, ry + 28, cam);
    }
    return { x: rx, y: ry };
  }

  function drawGiftBox(ctx, idx, p, liveT, cam) {
    const gx = 166;
    const gy = 158;
    const isBroken = idx === 1;
    const isVerified = idx >= 2;
    const shake = isBroken ? Math.sin(liveT * 18) * 1.2 : 0;

    ctx.save();
    ctx.translate(gx + shake, gy);

    if (idx === 2) {
      ctx.strokeStyle = '#22c55e';
      ctx.lineWidth = 2.5;
      drawRoundRect(ctx, -27, -23, 54, 46, 5);
      ctx.stroke();
    } else if (isBroken) {
      ctx.strokeStyle = '#ef4444';
      ctx.lineWidth = 2;
      drawRoundRect(ctx, -27, -23, 54, 46, 5);
      ctx.stroke();
    }

    // Box body
    ctx.fillStyle = '#f59e0b';
    drawRoundRect(ctx, -24, -14, 48, 34, 4);
    ctx.fill();
    ctx.fillStyle = '#fbbf24';
    drawRoundRect(ctx, -25, -20, 50, 10, 3);
    ctx.fill();

    // Ribbon seals (2 bundle markers)
    ctx.fillStyle = isBroken ? '#94a3b8' : '#dc2626';
    ctx.fillRect(-10, -20, 6, 40);
    ctx.fillRect(6, -20, 6, 40);

    // 22 label grid on box front
    const countUp = idx === 2 ? Math.min(22, Math.floor(p * 26)) : isVerified ? 22 : 12;
    for (let i = 0; i < 22; i++) {
      const col = i % 6;
      const row = Math.floor(i / 6);
      ctx.fillStyle = i < countUp ? (isBroken && i >= 12 ? '#ef4444' : '#dcfce7') : '#fde68a';
      ctx.fillRect(-20 + col * 6.8, -6 + row * 5.5, 4.5, 3.5);
    }

    if (isBroken) {
      ctx.fillStyle = '#ef4444';
      ctx.beginPath();
      ctx.arc(17, -17, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.font = '800 9px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('!', 17, -16.5);
    } else if (isVerified) {
      ctx.fillStyle = '#16a34a';
      ctx.beginPath();
      ctx.arc(17, -17, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(13.5, -17);
      ctx.lineTo(16, -14.5);
      ctx.lineTo(20.5, -19.5);
      ctx.stroke();
    }

    ctx.restore();
    if (idx !== 2) {
      drawPropLabel(ctx, 'Box · farm.html', gx, gy + 31, cam);
    }
    return { x: gx, y: gy };
  }

  function drawDome(ctx, dx, dy, label, idx, p, liveT, cam) {
    ctx.save();
    ctx.translate(dx, dy);

    if (idx === 3) {
      ctx.strokeStyle = '#38bdf8';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(0, -4, 29, Math.PI, 0);
      ctx.lineTo(29, 18);
      ctx.lineTo(-29, 18);
      ctx.closePath();
      ctx.stroke();
    }

    // Base
    ctx.fillStyle = '#475569';
    drawRoundRect(ctx, -26, 4, 52, 14, 4);
    ctx.fill();

    // Seed dial + feeder button
    const dialAngle = idx === 4 ? p * Math.PI * 2 : 0.4;
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.arc(-13, 11, 4.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#0f172a';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(-13, 11);
    ctx.lineTo(-13 + Math.cos(dialAngle) * 3.5, 11 + Math.sin(dialAngle) * 3.5);
    ctx.stroke();

    ctx.fillStyle = idx === 4 && Math.sin(p * Math.PI * 10) > 0 ? '#22c55e' : '#38bdf8';
    ctx.beginPath();
    ctx.arc(0, 11, 3, 0, Math.PI * 2);
    ctx.fill();

    // Cookie / batter inside
    const rise = idx >= 4 ? (idx === 4 ? p * 4 : 4) : 0;
    ctx.fillStyle = '#d97706';
    ctx.beginPath();
    ctx.arc(0, 2 - rise * 0.4, 8 + rise * 0.4, Math.PI, 0);
    ctx.fill();

    // Glass dome
    ctx.fillStyle = 'rgba(186, 230, 253, 0.38)';
    ctx.strokeStyle = '#7dd3fc';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(0, 4, 24, Math.PI, 0);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Specular highlight
    ctx.strokeStyle = 'rgba(255,255,255,0.7)';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(0, 4, 19, Math.PI * 1.15, Math.PI * 1.42);
    ctx.stroke();

    // Day badge during lockstep
    if (idx === 4) {
      const day = Math.min(5, Math.floor(p * 5) + 1);
      ctx.fillStyle = '#0f172a';
      drawRoundRect(ctx, 7, 7, 15, 8, 2);
      ctx.fill();
      ctx.fillStyle = '#fde047';
      ctx.font = '700 6.5px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      safeFillText(ctx, 'D' + day, 14.5, 11.2, cam, 'center');
    }

    ctx.fillStyle = '#e2e8f0';
    ctx.font = '700 7px system-ui, sans-serif';
    ctx.textBaseline = 'middle';
    safeFillText(ctx, label, 0, -24, cam, 'center');

    ctx.restore();
    return { x: dx, y: dy - 8 };
  }

  function drawScale(ctx, idx, p, liveT, cam) {
    if (idx < 5) return null;
    const sx = 348;
    const sy = 178;
    const isPlain = idx === 6;
    const tilt = isPlain ? lerp(-0.14, 0, engine.easeSpring(clamp01(p / 0.45))) : Math.sin(liveT * 10) * 0.09 - 0.08;

    ctx.save();
    ctx.translate(sx, sy);

    // Fulcrum base
    ctx.fillStyle = '#334155';
    ctx.beginPath();
    ctx.moveTo(-12, 16);
    ctx.lineTo(12, 16);
    ctx.lineTo(4, 0);
    ctx.lineTo(-4, 0);
    ctx.closePath();
    ctx.fill();

    // Status light
    ctx.fillStyle = isPlain ? '#22c55e' : '#ef4444';
    ctx.beginPath();
    ctx.arc(0, 10, 3.5, 0, Math.PI * 2);
    ctx.fill();

    // Balance beam
    ctx.save();
    ctx.rotate(tilt);
    ctx.fillStyle = '#94a3b8';
    drawRoundRect(ctx, -46, -2, 92, 4, 2);
    ctx.fill();

    // Left & right plates / cards
    const panOffsets = [-34, 34];
    for (let i = 0; i < 2; i++) {
      const px = panOffsets[i];
      if (isPlain) {
        // Plain paper index cards (JSON snapshots)
        ctx.fillStyle = '#ffffff';
        ctx.strokeStyle = '#22c55e';
        ctx.lineWidth = 1.4;
        drawRoundRect(ctx, px - 14, -14, 28, 12, 2);
        ctx.fill();
        ctx.stroke();
      } else {
        // Dome-branded trays
        ctx.fillStyle = i === 0 ? '#bae6fd' : '#fecaca';
        ctx.strokeStyle = i === 0 ? '#0284c7' : '#dc2626';
        ctx.lineWidth = 1.3;
        drawRoundRect(ctx, px - 14, -12, 28, 10, 2);
        ctx.fill();
        ctx.stroke();
      }
      // Cookie on each
      ctx.fillStyle = '#d97706';
      ctx.beginPath();
      ctx.arc(px, -13, 5.5, Math.PI, 0);
      ctx.fill();
    }

    ctx.restore();

    // Compare badge
    ctx.font = '800 8px system-ui, sans-serif';
    ctx.fillStyle = isPlain ? '#16a34a' : '#dc2626';
    safeFillText(ctx, isPlain ? '===' : '!==', 0, -24, cam, 'center');

    ctx.restore();
    return {
      leftCard: { x: sx - 34, y: sy - 10 },
      rightCard: { x: sx + 34, y: sy - 10 }
    };
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      const { idx, p } = getBeatInfo(t);
      const cam = getCamera(idx, p);

      drawBackdrop(ctx, liveT);

      let clipPt = { x: 235, y: 142 };
      let recipePt = { x: 98, y: 166 };
      let boxPt = { x: 166, y: 158 };
      let domeAPt = { x: 314, y: 140 };
      let domeBPt = { x: 382, y: 140 };
      let scalePts = null;

      engine.withCamera(ctx, cam, () => {
        clipPt = drawInspector(ctx, idx, p, liveT, cam);
        recipePt = drawRecipeSheet(ctx, idx, p, liveT, cam);
        boxPt = drawGiftBox(ctx, idx, p, liveT, cam);

        const domeY = idx >= 5 ? 128 : 148;
        domeAPt = drawDome(ctx, 314, domeY, 'VM A', idx, p, liveT, cam);
        domeBPt = drawDome(ctx, 382, domeY, 'VM B', idx, p, liveT, cam);

        if (idx !== 3 && idx < 5) {
          drawPropLabel(ctx, 'Domes · VM realms', 348, domeY + 30, cam);
        }

        scalePts = drawScale(ctx, idx, p, liveT, cam);
      });

      // Synced "that's ..." / "those are ..." spotlights in screen space
      if (idx === 0) {
        const s = worldToScreen(clipPt.x, clipPt.y, cam);
        drawCallout(ctx, "that's verify.mjs", [s], s.x, s.y - 44, '#f59e0b');
      } else if (idx === 1) {
        const s = worldToScreen(recipePt.x, recipePt.y, cam);
        drawCallout(ctx, "that's app.html", [s], s.x, s.y - 46, '#38bdf8');
      } else if (idx === 2) {
        const s = worldToScreen(boxPt.x, boxPt.y, cam);
        drawCallout(ctx, "that's farm.html", [s], s.x + 12, s.y - 50, '#22c55e');
      } else if (idx === 3) {
        const sA = worldToScreen(domeAPt.x, domeAPt.y, cam);
        const sB = worldToScreen(domeBPt.x, domeBPt.y, cam);
        drawCallout(ctx, 'those are VM realms', [sA, sB], (sA.x + sB.x) / 2, sA.y - 44, '#38bdf8');
      } else if (idx === 6 && scalePts) {
        const sL = worldToScreen(scalePts.leftCard.x, scalePts.leftCard.y, cam);
        const sR = worldToScreen(scalePts.rightCard.x, scalePts.rightCard.y, cam);
        drawCallout(ctx, 'those are JSON snapshots', [sL, sR], (sL.x + sR.x) / 2, sL.y - 48, '#22c55e');
      }

      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
