export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: 'Stakes',
      start: 0,
      end: 2.4,
      caption: 'V1.1.0 needs 3 new slots in farm.html',
      narration: 'Lunch rush hits, and our sealed lunchbox—that\u2019s farm.html—needs three brand-new compartments.'
    },
    {
      label: 'Direct Edit Shortcut',
      start: 2.4,
      end: 4.8,
      caption: 'Shortcut: editing farm.html directly',
      narration: 'One cook takes a shortcut, carving straight into the sealed tray directly.'
    },
    {
      label: 'Bridge & IDs Break',
      start: 4.8,
      end: 7.4,
      caption: 'Direct edits break starter.html wiring & IDs',
      narration: 'Snap! Hidden wires—that\u2019s the starter.html bridge—tear apart and original buttons break.'
    },
    {
      label: 'CRLF Mismatch Leak',
      start: 7.4,
      end: 9.8,
      caption: 'Raw Windows CRLF edges jam marker lookups',
      narration: 'Even raw-pasting cards jams—those are Windows CRLF edges blocking every slot marker.'
    },
    {
      label: 'Normalize & Fail-Fast',
      start: 9.8,
      end: 12.4,
      caption: 'build.mjs normalizes \\r\\n to \\n & checks markers',
      narration: 'The master packer—that\u2019s build.mjs—trims every edge flat and checks strict slot markers.'
    },
    {
      label: 'Modular Splice',
      start: 12.4,
      end: 15.0,
      caption: 'Splices game.css, app.html, and game.js',
      narration: 'It cleanly snaps in three bowls—those are game.css, app.html, and game.js.'
    },
    {
      label: '22 DOM Contract',
      start: 15.0,
      end: 17.6,
      caption: '19 baseline IDs + 3 V1.1.0 IDs = 22 total',
      narration: 'Nineteen original buttons stay put, plus three new ones—that\u2019s the 22 DOM contract.'
    },
    {
      label: 'Verified Bundle',
      start: 17.6,
      end: 20.0,
      caption: 'verify.mjs passes; farm.html ready',
      narration: 'The inspector—that\u2019s verify.mjs—checks all twenty-two slots, sealing a flawless farm.html bundle.'
    }
  ];

  const duration = 20.0;
  const rng = engine.createRNG(4219);
  const sparks = [];
  for (let i = 0; i < 14; i++) {
    const a = rng() * Math.PI * 2;
    const sp = 18 + rng() * 34;
    sparks.push({ vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 12, size: 1.4 + rng() * 1.8 });
  }

  const camTargets = [
    { x: 240, y: 135, zoom: 1.0 },
    { x: 236, y: 137, zoom: 1.12 },
    { x: 224, y: 150, zoom: 1.24 },
    { x: 282, y: 138, zoom: 1.20 },
    { x: 175, y: 136, zoom: 1.16 },
    { x: 246, y: 134, zoom: 1.08 },
    { x: 240, y: 154, zoom: 1.22 },
    { x: 240, y: 135, zoom: 1.0 }
  ];

  function clamp01(v) {
    return v < 0 ? 0 : v > 1 ? 1 : v;
  }

  function lerp(a, b, p) {
    return a + (b - a) * p;
  }

  function smooth(p) {
    const c = clamp01(p);
    return c * c * (3 - 2 * c);
  }

  function roundRect(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function drawPill(ctx, text, cx, cy, bg, fg, border) {
    ctx.save();
    ctx.font = 'bold 8px sans-serif';
    const tw = ctx.measureText(text).width;
    const pw = tw + 10;
    const ph = 14;
    roundRect(ctx, cx - pw * 0.5, cy - ph * 0.5, pw, ph, 7);
    ctx.fillStyle = bg;
    ctx.fill();
    if (border) {
      ctx.strokeStyle = border;
      ctx.lineWidth = 1;
      ctx.stroke();
    }
    ctx.fillStyle = fg;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, cx, cy + 0.5);
    ctx.restore();
  }

  function drawCallout(ctx, text, bx, by, targets, accent) {
    ctx.save();
    for (let i = 0; i < targets.length; i++) {
      const tx = targets[i][0];
      const ty = targets[i][1];
      ctx.beginPath();
      ctx.moveTo(bx, by);
      ctx.lineTo(tx, ty);
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1.6;
      ctx.stroke();
      const ang = Math.atan2(ty - by, tx - bx);
      ctx.beginPath();
      ctx.moveTo(tx, ty);
      ctx.lineTo(tx - Math.cos(ang - 0.45) * 5, ty - Math.sin(ang - 0.45) * 5);
      ctx.lineTo(tx - Math.cos(ang + 0.45) * 5, ty - Math.sin(ang + 0.45) * 5);
      ctx.closePath();
      ctx.fillStyle = accent;
      ctx.fill();
    }
    drawPill(ctx, text, bx, by, '#132238', '#fff8e1', accent);
    ctx.restore();
  }

  function drawGlowRing(ctx, x, y, w, h, r, color, liveT) {
    ctx.save();
    const pulse = 0.65 + 0.35 * Math.sin(liveT * 5.2);
    ctx.globalAlpha = pulse;
    roundRect(ctx, x - 3, y - 3, w + 6, h + 6, r + 2);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.4;
    ctx.stroke();
    ctx.restore();
  }

  function drawBackdrop(ctx, liveT) {
    const wallGrad = ctx.createLinearGradient(0, 0, 0, 165);
    wallGrad.addColorStop(0, '#e8f4f8');
    wallGrad.addColorStop(1, '#fdf6e9');
    ctx.fillStyle = wallGrad;
    ctx.fillRect(0, 0, 480, 165);

    ctx.strokeStyle = 'rgba(180, 202, 214, 0.35)';
    ctx.lineWidth = 1;
    for (let gx = 0; gx < 480; gx += 32) {
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.lineTo(gx, 165);
      ctx.stroke();
    }
    for (let gy = 0; gy < 165; gy += 28) {
      ctx.beginPath();
      ctx.moveTo(0, gy);
      ctx.lineTo(480, gy);
      ctx.stroke();
    }

    ctx.fillStyle = 'rgba(255, 244, 210, 0.38)';
    ctx.beginPath();
    ctx.moveTo(40, 0);
    ctx.lineTo(155, 0);
    ctx.lineTo(220, 165);
    ctx.lineTo(0, 165);
    ctx.closePath();
    ctx.fill();

    const woodGrad = ctx.createLinearGradient(0, 165, 0, 270);
    woodGrad.addColorStop(0, '#d8a46f');
    woodGrad.addColorStop(0.12, '#c88d55');
    woodGrad.addColorStop(1, '#9e6637');
    ctx.fillStyle = woodGrad;
    ctx.fillRect(0, 165, 480, 105);

    ctx.fillStyle = '#e6b885';
    ctx.fillRect(0, 163, 480, 4);

    ctx.strokeStyle = 'rgba(120, 70, 30, 0.18)';
    ctx.lineWidth = 1;
    for (let ly = 182; ly < 265; ly += 18) {
      ctx.beginPath();
      ctx.moveTo(0, ly);
      ctx.lineTo(480, ly + Math.sin(ly + liveT * 0.1) * 0.5);
      ctx.stroke();
    }
  }

  function getBeatIndex(t) {
    for (let i = 0; i < beats.length; i++) {
      if (t >= beats[i].start && t < beats[i].end) return i;
    }
    return beats.length - 1;
  }

  function getCamera(t, bi) {
    const cur = camTargets[bi];
    const prev = bi > 0 ? camTargets[bi - 1] : cur;
    const p = smooth((t - beats[bi].start) / 0.45);
    return {
      x: lerp(prev.x, cur.x, p),
      y: lerp(prev.y, cur.y, p),
      zoom: lerp(prev.zoom, cur.zoom, p)
    };
  }

  function render(ctx, { t, liveT }) {
    drawBackdrop(ctx, liveT);
    const bi = getBeatIndex(t);
    const bt = t - beats[bi].start;
    const bDur = beats[bi].end - beats[bi].start;
    const bp = clamp01(bt / bDur);
    const cam = getCamera(t, bi);

    engine.withCamera(ctx, cam, () => {
      const trayX = 166;
      const trayY = 104;
      const trayW = 148;
      const trayH = 68;
      const bayW = 42;
      const bayH = 38;
      const bayY = trayY + 10;
      const bayXs = [trayX + 8, trayX + 53, trayX + 98];

      const isBroken = bi === 2;
      const isJammed = bi === 3;
      const isSpliced = bi >= 5;
      const isLidOn = bi === 0 || bi === 1 || bi === 7;
      const lidSnap = bi === 7 ? engine.easeSpring(clamp01(bp * 1.8)) : 1;
      const trayShake = isBroken ? engine.boilOffset(liveT, 7, 1.5) : 0;

      // Tray shadow
      ctx.fillStyle = 'rgba(65, 35, 15, 0.22)';
      roundRect(ctx, trayX + 3, trayY + 5, trayW, trayH, 10);
      ctx.fill();

      // Hidden under-tray heater wires (starter.html bridge)
      ctx.save();
      const wireY = trayY + trayH - 2;
      ctx.lineWidth = 2.4;
      if (isBroken) {
        ctx.strokeStyle = '#ff6b35';
        ctx.beginPath();
        ctx.moveTo(trayX + 14, wireY);
        ctx.quadraticCurveTo(trayX + 46, wireY + 10, trayX + 68, wireY + 6);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(trayX + 82, wireY + 9);
        ctx.quadraticCurveTo(trayX + 110, wireY + 12, trayX + 134, wireY);
        ctx.stroke();
      } else {
        ctx.strokeStyle = '#e67e22';
        ctx.beginPath();
        ctx.moveTo(trayX + 14, wireY);
        ctx.quadraticCurveTo(trayX + 74, wireY + 8, trayX + 134, wireY);
        ctx.stroke();
      }
      ctx.restore();

      // Pre-wired bento tray body
      ctx.save();
      ctx.translate(trayShake, 0);
      roundRect(ctx, trayX, trayY, trayW, trayH, 10);
      ctx.fillStyle = '#334155';
      ctx.fill();
      ctx.strokeStyle = '#1e293b';
      ctx.lineWidth = 2;
      ctx.stroke();

      // 3 Slot bays
      const bayColors = ['#2dd4bf', '#fb7185', '#fbbf24'];
      const bayNames = ['css', 'html', 'js'];
      for (let i = 0; i < 3; i++) {
        roundRect(ctx, bayXs[i], bayY, bayW, bayH, 6);
        ctx.fillStyle = '#1e293b';
        ctx.fill();
        ctx.strokeStyle = bi === 4 ? '#38bdf8' : '#475569';
        ctx.lineWidth = bi === 4 ? 1.8 : 1;
        ctx.stroke();

        if (isSpliced) {
          const dropP = bi === 5 ? engine.easeSpring(clamp01((bp - i * 0.14) * 2.2)) : 1;
          const dy = lerp(-24, 0, dropP);
          roundRect(ctx, bayXs[i] + 3, bayY + 3 + dy, bayW - 6, bayH - 6, 4);
          ctx.fillStyle = bayColors[i];
          ctx.fill();
          ctx.fillStyle = '#0f172a';
          ctx.font = 'bold 7px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText(bayNames[i], bayXs[i] + bayW * 0.5, bayY + 21 + dy);
        }
      }

      // 22 Snap-buttons rail along tray front
      const btnStartX = trayX + 10;
      const btnY = trayY + trayH - 12;
      for (let b = 0; b < 22; b++) {
        const bx = btnStartX + b * 5.9;
        const isV110 = b >= 19;
        let popped = false;
        if (isBroken && b === 4) popped = true;
        if (isV110 && bi < 6) continue;
        const clickP = (isV110 && bi === 6) ? engine.easeSpring(clamp01((bp - (b - 19) * 0.18) * 2.6)) : 1;
        const byOff = popped ? -12 - bp * 8 : lerp(-10, 0, clickP);
        const bxOff = popped ? -6 : 0;
        ctx.beginPath();
        ctx.arc(bx + bxOff, btnY + byOff, 2.2, 0, Math.PI * 2);
        if (popped) {
          ctx.fillStyle = '#ef4444';
        } else if (bi >= 6) {
          ctx.fillStyle = isV110 ? '#facc15' : '#22c55e';
        } else {
          ctx.fillStyle = '#94a3b8';
        }
        ctx.fill();
      }

      // Sealed bento lid
      if (isLidOn) {
        const lidOffY = bi === 7 ? lerp(-26, 0, lidSnap) : 0;
        ctx.save();
        ctx.globalAlpha = bi === 0 ? 0.88 : bi === 1 ? 0.86 : 0.92;
        roundRect(ctx, trayX - 2, trayY - 3 + lidOffY, trayW + 4, trayH - 8, 10);
        ctx.fillStyle = bi === 7 ? '#d1fae5' : '#e2e8f0';
        ctx.fill();
        ctx.strokeStyle = bi === 7 ? '#10b981' : '#64748b';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.fillStyle = '#1e293b';
        ctx.font = 'bold 9px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(bi === 7 ? 'VERIFIED BENTO' : 'SEALED BENTO', trayX + trayW * 0.5, trayY + 26 + lidOffY);
        ctx.restore();
      }
      ctx.restore();

      // Beat 0: 3 floating V1.1.0 tags waiting
      if (bi === 0) {
        const tags = ['weather', 'golden egg', 'auto-feeder'];
        for (let i = 0; i < 3; i++) {
          const bob = engine.boilOffset(liveT, 20 + i, 2.0);
          drawPill(ctx, '+ ' + tags[i], 376, 86 + i * 22 + bob, '#fef3c7', '#92400e', '#f59e0b');
        }
      }

      // Beat 1 & 2: Hurried cook knife & sparks
      if (bi === 1 || bi === 2) {
        const stab = bi === 1 ? Math.sin(bp * Math.PI * 3) * 8 : 6;
        ctx.save();
        ctx.translate(226, 78 + stab);
        ctx.rotate(-0.45);
        ctx.fillStyle = '#cbd5e1';
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(34, 4);
        ctx.lineTo(0, 12);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = '#7c2d12';
        roundRect(ctx, -18, 1, 18, 8, 3);
        ctx.fill();
        ctx.restore();

        if (bi === 2) {
          for (let s = 0; s < sparks.length; s++) {
            const sp = sparks[s];
            const age = (bt * 1.4) % 1;
            ctx.fillStyle = s % 2 === 0 ? '#fde047' : '#f97316';
            ctx.beginPath();
            ctx.arc(236 + sp.vx * age, 168 + sp.vy * age, sp.size * (1 - age * 0.5), 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

      // Three ingredient prep bowls (game.css, app.html, game.js)
      const bowlPositions = [
        [362, 92],
        [362, 126],
        [362, 160]
      ];
      if (bi !== 5 && bi !== 7) {
        for (let i = 0; i < 3; i++) {
          const bx = bowlPositions[i][0];
          const by = bowlPositions[i][1];
          ctx.fillStyle = '#f8fafc';
          ctx.beginPath();
          ctx.ellipse(bx, by, 18, 10, 0, 0, Math.PI);
          ctx.fill();
          ctx.strokeStyle = '#64748b';
          ctx.lineWidth = 1.4;
          ctx.stroke();
          ctx.fillStyle = bayColors[i];
          ctx.beginPath();
          ctx.ellipse(bx, by, 16, 5, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = '#0f172a';
          ctx.font = 'bold 7px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText(bayNames[i], bx, by + 2);
        }
      }

      // Beat 3: Jammed folded paper edges (Windows CRLF)
      const crlfTargets = [];
      if (isJammed) {
        const jamX = lerp(346, 304, smooth(bp * 1.6));
        for (let i = 0; i < 3; i++) {
          const cy = 96 + i * 24;
          roundRect(ctx, jamX, cy, 34, 16, 2);
          ctx.fillStyle = '#fffbeb';
          ctx.fill();
          ctx.strokeStyle = '#d97706';
          ctx.lineWidth = 1.2;
          ctx.stroke();
          // Folded dog-ear CRLF edge
          ctx.fillStyle = '#ef4444';
          ctx.beginPath();
          ctx.moveTo(jamX - 6, cy + 2);
          ctx.lineTo(jamX + 2, cy);
          ctx.lineTo(jamX + 2, cy + 14);
          ctx.lineTo(jamX - 5, cy + 10);
          ctx.closePath();
          ctx.fill();
          crlfTargets.push([jamX - 2, cy + 7]);
        }
      }

      // Master packer & paper-edge trimmer (build.mjs)
      const trimmerX = 68;
      const trimmerY = 104;
      ctx.save();
      roundRect(ctx, trimmerX, trimmerY, 64, 52, 6);
      ctx.fillStyle = '#1d4ed8';
      ctx.fill();
      ctx.strokeStyle = '#1e3a8a';
      ctx.lineWidth = 1.8;
      ctx.stroke();
      const bladeAng = bi === 4 ? -0.55 + Math.sin(bp * Math.PI * 4) * 0.45 : -0.4;
      ctx.save();
      ctx.translate(trimmerX + 54, trimmerY + 12);
      ctx.rotate(bladeAng);
      ctx.fillStyle = '#e2e8f0';
      ctx.fillRect(-46, -3, 48, 6);
      ctx.fillStyle = '#f59e0b';
      roundRect(ctx, -56, -4, 14, 8, 3);
      ctx.fill();
      ctx.restore();
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 7px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('TRIMMER', trimmerX + 32, trimmerY + 38);
      ctx.restore();

      // Lunch inspector with clipboard (verify.mjs)
      const inspX = 354;
      const inspY = 104;
      if (bi === 7 || bi === 6) {
        ctx.save();
        roundRect(ctx, inspX, inspY, 54, 62, 6);
        ctx.fillStyle = '#fefce8';
        ctx.fill();
        ctx.strokeStyle = '#854d0e';
        ctx.lineWidth = 1.8;
        ctx.stroke();
        roundRect(ctx, inspX + 15, inspY - 4, 24, 8, 3);
        ctx.fillStyle = '#64748b';
        ctx.fill();
        for (let r = 0; r < 3; r++) {
          const ry = inspY + 16 + r * 14;
          ctx.strokeStyle = '#16a34a';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(inspX + 10, ry);
          ctx.lineTo(inspX + 13, ry + 3);
          ctx.lineTo(inspX + 19, ry - 4);
          ctx.stroke();
          ctx.fillStyle = '#475569';
          ctx.fillRect(inspX + 24, ry - 2, 20, 3);
        }
        ctx.restore();
      }

      // Prop pairing labels (avoiding redundant labels on active "that's ..." targets)
      if (bi !== 0) {
        drawPill(ctx, 'Lunchbox \u00b7 farm.html', 240, 88, '#f1f5f9', '#1e293b', '#94a3b8');
      }
      if (bi !== 2 && bi !== 6) {
        drawPill(ctx, 'Tray \u00b7 starter.html', 240, 186, '#f1f5f9', '#1e293b', '#94a3b8');
      }
      if (bi !== 4) {
        drawPill(ctx, 'Trimmer \u00b7 build.mjs', 100, 172, '#eff6ff', '#1e3a8a', '#3b82f6');
      }
      if (bi !== 5 && bi !== 7) {
        drawPill(ctx, 'Prep bowls \u00b7 css / html / js', 362, 186, '#f8fafc', '#0f172a', '#64748b');
      }
      if (bi === 6) {
        drawPill(ctx, 'Inspector \u00b7 verify.mjs', 381, 180, '#fefce8', '#713f12', '#eab308');
      }

      // Synced "that's ..." / "those are ..." spotlights
      if (bi === 0) {
        drawGlowRing(ctx, trayX, trayY, trayW, trayH, 10, '#f59e0b', liveT);
        drawCallout(ctx, 'that\u2019s farm.html', 240, 74, [[240, 102]], '#f59e0b');
      } else if (bi === 2) {
        drawGlowRing(ctx, trayX + 12, trayY + trayH - 4, 124, 16, 6, '#f97316', liveT);
        drawCallout(ctx, 'that\u2019s starter.html', 240, 198, [[240, 178]], '#f97316');
      } else if (bi === 3) {
        for (let i = 0; i < crlfTargets.length; i++) {
          drawGlowRing(ctx, crlfTargets[i][0] - 5, crlfTargets[i][1] - 6, 12, 12, 4, '#ef4444', liveT);
        }
        drawCallout(ctx, 'those are Windows CRLF', 245, 68, crlfTargets, '#ef4444');
      } else if (bi === 4) {
        drawGlowRing(ctx, trimmerX, trimmerY, 64, 52, 6, '#38bdf8', liveT);
        drawCallout(ctx, 'that\u2019s build.mjs', 100, 80, [[100, 102]], '#38bdf8');
      } else if (bi === 5) {
        const bowlTargets = [];
        for (let i = 0; i < 3; i++) {
          drawGlowRing(ctx, bayXs[i], bayY, bayW, bayH, 6, '#2dd4bf', liveT);
          bowlTargets.push([bayXs[i] + bayW * 0.5, bayY + 4]);
        }
        drawCallout(ctx, 'those are game.css, app.html, game.js', 240, 68, bowlTargets, '#2dd4bf');
      } else if (bi === 6) {
        drawGlowRing(ctx, trayX + 6, btnY - 6, 136, 12, 5, '#22c55e', liveT);
        drawCallout(ctx, 'that\u2019s the 22 DOM contract', 240, 198, [[240, btnY + 4]], '#22c55e');
      } else if (bi === 7) {
        drawGlowRing(ctx, inspX, inspY, 54, 62, 6, '#10b981', liveT);
        drawCallout(ctx, 'that\u2019s verify.mjs', 381, 80, [[381, 102]], '#10b981');
      }
    });

    engine.drawSafeHud(ctx, t, beats);
  }

  return engine.mount(container, { duration, beats, meta, render });
}
