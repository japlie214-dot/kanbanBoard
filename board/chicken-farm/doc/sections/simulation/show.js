export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: "Identical Coops",
      start: 0,
      end: 2.4,
      caption: "Same seed, identical start",
      narration: "Two identical coops start with the same seed tag—that's the starting seed."
    },
    {
      label: "The Daily Wheel",
      start: 2.4,
      end: 5.0,
      caption: "G.rng drives daily outcomes",
      narration: "Each morning, a numbered crank wheel picks weather and eggs—that's the seeded RNG."
    },
    {
      label: "The Shortcut Trap",
      start: 5.0,
      end: 7.6,
      caption: "Shortcut: wander() pulls G.rng",
      narration: "Shortcut: wire the hens' yard fidgeting to that same wheel—that's wander sharing RNG."
    },
    {
      label: "Frame-Rate Drift",
      start: 7.6,
      end: 10.2,
      caption: "Faster frames consume extra rolls",
      narration: "On a faster screen, hens fidget more and yank the wheel past sunny weather."
    },
    {
      label: "Broken Replay",
      start: 10.2,
      end: 12.8,
      caption: "Same seed, mismatched fates",
      narration: "Same seed, different tomorrow—one coop gets rain and a fox raid from frame drift."
    },
    {
      label: "Separate Shaker",
      start: 12.8,
      end: 15.4,
      caption: "wander() isolated on Math.random\u0028\u0029",
      narration: "The fix: give wandering hens a loose shaker—that's Math.random—off the main wheel."
    },
    {
      label: "Locked Daily Chores",
      start: 15.4,
      end: 18.0,
      caption: "Only nextDay() advances G.rng",
      narration: "Now only daily chores turn the wheel—that's nextDay—keeping weather and golden eggs identical."
    },
    {
      label: "Safe Old Ledgers",
      start: 18.0,
      end: 20.6,
      caption: "load() coerces legacy saves",
      narration: "Old save notebooks missing weather or auto-feeder get safe defaults—that's legacy save migration."
    },
    {
      label: "Verified Replay",
      start: 20.6,
      end: 23.2,
      caption: "Deterministic replay verified",
      narration: "Both coops match day for day, and an automated checklist—that's verify.mjs—confirms the replay."
    }
  ];

  const duration = 23.2;
  const rng = engine.createRNG(4207);
  const grassTufts = Array.from({ length: 24 }, () => ({
    x: 24 + rng() * 432,
    y: 168 + rng() * 54,
    h: 4 + rng() * 4
  }));

  function clamp01(v) {
    return v < 0 ? 0 : v > 1 ? 1 : v;
  }

  function lerp(a, b, u) {
    return a + (b - a) * u;
  }

  function smoothStep(u) {
    const c = clamp01(u);
    return c * c * (3 - 2 * c);
  }

  function getCamera(t) {
    const shots = [
      { t: 0.0, x: 240, y: 135, zoom: 1.0 },
      { t: 2.4, x: 184, y: 132, zoom: 1.22 },
      { t: 5.0, x: 162, y: 150, zoom: 1.18 },
      { t: 7.6, x: 240, y: 135, zoom: 1.04 },
      { t: 10.2, x: 240, y: 135, zoom: 1.0 },
      { t: 12.8, x: 240, y: 140, zoom: 1.1 },
      { t: 15.4, x: 240, y: 134, zoom: 1.06 },
      { t: 18.0, x: 240, y: 135, zoom: 1.14 },
      { t: 20.6, x: 240, y: 135, zoom: 1.0 }
    ];
    let idx = 0;
    for (let i = 0; i < shots.length - 1; i++) {
      if (t >= shots[i + 1].t) idx = i + 1;
    }
    const cur = shots[idx];
    const prev = idx > 0 ? shots[idx - 1] : cur;
    const u = smoothStep(clamp01((t - cur.t) / 0.55));
    return {
      x: lerp(prev.x, cur.x, u),
      y: lerp(prev.y, cur.y, u),
      zoom: lerp(prev.zoom, cur.zoom, u)
    };
  }

  function drawPill(ctx, x, y, text, bg, fg, border) {
    ctx.save();
    ctx.font = "bold 9px system-ui, sans-serif";
    const w = Math.min(200, ctx.measureText(text).width + 12);
    const h = 16;
    const rx = Math.max(34, Math.min(446 - w, x - w / 2));
    const ry = Math.max(38, Math.min(224 - h, y - h / 2));
    ctx.fillStyle = bg;
    ctx.beginPath();
    ctx.roundRect(rx, ry, w, h, 8);
    ctx.fill();
    if (border) {
      ctx.strokeStyle = border;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    ctx.fillStyle = fg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, rx + w / 2, ry + h / 2 + 0.5);
    ctx.restore();
    return { cx: rx + w / 2, cy: ry + h / 2, bottom: ry + h, top: ry };
  }

  function drawCallout(ctx, label, labelX, labelY, targets) {
    ctx.save();
    const box = drawPill(ctx, labelX, labelY, label, "#fff7d6", "#5c3d00", "#e59c1b");
    ctx.strokeStyle = "#e59c1b";
    ctx.lineWidth = 1.8;
    for (const pt of targets) {
      const startY = pt.y > box.cy ? box.bottom : box.top;
      ctx.beginPath();
      ctx.moveTo(box.cx, startY);
      ctx.lineTo(pt.x, pt.y);
      ctx.stroke();
      ctx.fillStyle = "#e59c1b";
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 2.8, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawBackdrop(ctx, t, liveT) {
    const stormR = clamp01((t - 10.2) / 0.6) * (1 - clamp01((t - 12.8) / 0.5));
    const skyGrad = ctx.createLinearGradient(0, 0, 0, 165);
    skyGrad.addColorStop(0, "#89cff0");
    skyGrad.addColorStop(1, "#dff4ff");
    ctx.fillStyle = skyGrad;
    ctx.fillRect(0, 0, 480, 165);

    if (stormR > 0.02) {
      ctx.fillStyle = `rgba(60, 78, 102, ${0.72 * stormR})`;
      ctx.fillRect(240, 0, 240, 165);
    }

    ctx.fillStyle = "#ffe169";
    ctx.beginPath();
    ctx.arc(62, 54, 16, 0, Math.PI * 2);
    ctx.fill();

    const cloudDrift = (liveT * 6) % 520;
    ctx.fillStyle = "rgba(255,255,255,0.85)";
    ctx.beginPath();
    ctx.arc((cloudDrift + 120) % 500 - 10, 52, 12, 0, Math.PI * 2);
    ctx.arc((cloudDrift + 134) % 500 - 10, 49, 15, 0, Math.PI * 2);
    ctx.arc((cloudDrift + 148) % 500 - 10, 53, 11, 0, Math.PI * 2);
    ctx.fill();

    const groundGrad = ctx.createLinearGradient(0, 162, 0, 270);
    groundGrad.addColorStop(0, "#7bc950");
    groundGrad.addColorStop(1, "#4e9a34");
    ctx.fillStyle = groundGrad;
    ctx.fillRect(0, 162, 480, 108);

    ctx.strokeStyle = "#3e8027";
    ctx.lineWidth = 1.4;
    for (const g of grassTufts) {
      const sway = Math.sin(liveT * 2.1 + g.x * 0.1) * 1.4;
      ctx.beginPath();
      ctx.moveTo(g.x, g.y);
      ctx.lineTo(g.x - 2 + sway, g.y - g.h);
      ctx.moveTo(g.x + 2, g.y);
      ctx.lineTo(g.x + 3 + sway, g.y - g.h * 0.85);
      ctx.stroke();
    }

    ctx.strokeStyle = "rgba(255,255,255,0.45)";
    ctx.setLineDash([4, 4]);
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(240, 38);
    ctx.lineTo(240, 224);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  function drawCoopSide(ctx, baseX, side, t, liveT, opts) {
    const coopX = baseX - 58;
    const coopY = 104;
    const boil = engine.boilOffset(liveT, side === 0 ? 11 : 29, 0.5);

    // Fence & post
    ctx.fillStyle = "#a47148";
    ctx.fillRect(baseX + 38, 134, 42, 6);
    ctx.fillRect(baseX + 38, 150, 42, 6);
    ctx.fillStyle = "#7f5539";
    ctx.fillRect(baseX + 54, 114, 10, 56);

    // Coop body
    ctx.fillStyle = "#d4a373";
    ctx.fillRect(coopX, coopY + 18, 72, 48);
    ctx.strokeStyle = "#6f4518";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(coopX, coopY + 18, 72, 48);

    // Roof
    ctx.fillStyle = "#b54632";
    ctx.beginPath();
    ctx.moveTo(coopX - 6, coopY + 20);
    ctx.lineTo(coopX + 36, coopY - 4);
    ctx.lineTo(coopX + 78, coopY + 20);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Coop door
    ctx.fillStyle = "#3b2818";
    ctx.beginPath();
    ctx.roundRect(coopX + 24, coopY + 38, 22, 28, [10, 10, 0, 0]);
    ctx.fill();

    // Weather vane / chore bell
    const vaneX = coopX + 36;
    const vaneY = coopY - 4;
    ctx.strokeStyle = "#4a4e69";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(vaneX, vaneY);
    ctx.lineTo(vaneX, vaneY - 14);
    ctx.stroke();
    const bellRing = opts.bellActive ? Math.sin(liveT * 18) * 3 : 0;
    ctx.fillStyle = opts.bellHighlight ? "#ffd166" : "#e0a96d";
    ctx.beginPath();
    ctx.arc(vaneX + bellRing, vaneY - 14, 5, Math.PI, 0);
    ctx.lineTo(vaneX + 6 + bellRing, vaneY - 9);
    ctx.lineTo(vaneX - 6 + bellRing, vaneY - 9);
    ctx.closePath();
    ctx.fill();
    if (opts.bellHighlight) {
      ctx.strokeStyle = "#ff9f1c";
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    // Brass luggage tag ('henhouse')
    const tagX = coopX + 6;
    const tagY = coopY + 30;
    ctx.save();
    ctx.translate(tagX, tagY);
    ctx.rotate(Math.sin(liveT * 2 + side) * 0.04);
    ctx.fillStyle = opts.tagHighlight ? "#ffe066" : "#e9c46a";
    ctx.strokeStyle = opts.tagHighlight ? "#f77f00" : "#8c6239";
    ctx.lineWidth = opts.tagHighlight ? 2.2 : 1.2;
    ctx.beginPath();
    ctx.roundRect(-8, 0, 16, 11, 3);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#5c3d00";
    ctx.font = "bold 5px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("SEED", 0, 7.5);
    ctx.restore();

    // Numbered fence-post crank wheel
    const wheelX = baseX + 59;
    const wheelY = 124;
    ctx.save();
    ctx.translate(wheelX, wheelY);
    ctx.rotate(opts.wheelAngle);
    ctx.fillStyle = opts.wheelHighlight ? "#ffe066" : "#d4a373";
    ctx.strokeStyle = opts.wheelHighlight ? "#f77f00" : "#6f4518";
    ctx.lineWidth = opts.wheelHighlight ? 2.4 : 1.6;
    ctx.beginPath();
    ctx.arc(0, 0, 15, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    for (let k = 0; k < 6; k++) {
      const a = (k * Math.PI) / 3;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(Math.cos(a) * 14, Math.sin(a) * 14);
      ctx.stroke();
    }
    ctx.fillStyle = "#5c3d00";
    ctx.beginPath();
    ctx.arc(0, 0, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Hens in the yard
    const henX = baseX + 4 + Math.sin(liveT * opts.henSpeed + side * 2) * 16;
    const henY = 178 + Math.abs(Math.sin(liveT * opts.henSpeed * 2.2)) * -4 + boil;
    const peck = Math.sin(liveT * opts.henSpeed * 3.1) > 0.4 ? 0.35 : 0;

    // Strings from hen foot to wheel during shortcut & drift
    if (opts.wired) {
      ctx.save();
      ctx.strokeStyle = opts.wireHighlight ? "#ef476f" : "#e63946";
      ctx.lineWidth = opts.wireHighlight ? 2.4 : 1.4;
      ctx.beginPath();
      ctx.moveTo(henX + 4, henY + 8);
      ctx.quadraticCurveTo((henX + wheelX) / 2, 162, wheelX, wheelY + 12);
      ctx.stroke();
      ctx.restore();
    }

    // Hen body
    ctx.save();
    ctx.translate(henX, henY);
    ctx.rotate(peck);
    ctx.fillStyle = "#fff8e7";
    ctx.strokeStyle = "#8d6e63";
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.ellipse(0, 0, 11, 8, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(9, -6, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#e63946";
    ctx.beginPath();
    ctx.arc(9, -11, 2.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#f4a261";
    ctx.beginPath();
    ctx.moveTo(14, -6);
    ctx.lineTo(18, -4.5);
    ctx.lineTo(14, -3);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Loose marble shaker (Math.random) from beat 5 onward
    if (opts.shaker) {
      const sx = henX - 18;
      const sy = henY - 8 + Math.sin(liveT * 10 + side) * 2;
      ctx.save();
      ctx.translate(sx, sy);
      ctx.rotate(Math.sin(liveT * 12) * 0.25);
      ctx.fillStyle = opts.shakerHighlight ? "#80ffdb" : "#4ea8de";
      ctx.strokeStyle = opts.shakerHighlight ? "#06d6a0" : "#1d3557";
      ctx.lineWidth = opts.shakerHighlight ? 2.2 : 1.3;
      ctx.beginPath();
      ctx.roundRect(-5, -7, 10, 14, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#fff";
      ctx.beginPath();
      ctx.arc(-1.5, -1, 1.5, 0, Math.PI * 2);
      ctx.arc(2, 2, 1.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Golden egg basket
    const basketX = baseX - 48;
    const basketY = 186;
    ctx.fillStyle = "#b08968";
    ctx.beginPath();
    ctx.roundRect(basketX - 12, basketY, 24, 12, 4);
    ctx.fill();
    if (opts.goldenEgg) {
      ctx.fillStyle = "#ffd700";
      ctx.strokeStyle = "#b8860b";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(basketX, basketY - 1, 5, 6.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }

    // Storm & fox on broken replay
    if (opts.rainAndFox) {
      ctx.fillStyle = "#495057";
      ctx.beginPath();
      ctx.arc(baseX - 10, 66, 14, 0, Math.PI * 2);
      ctx.arc(baseX + 8, 64, 16, 0, Math.PI * 2);
      ctx.arc(baseX + 24, 67, 12, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#90e0ef";
      ctx.lineWidth = 1.2;
      for (let r = 0; r < 5; r++) {
        const rx = baseX - 14 + r * 10;
        const ry = 82 + ((liveT * 60 + r * 17) % 30);
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 2, ry + 7);
        ctx.stroke();
      }
      // Sneaking fox
      const foxX = baseX + 22 - Math.sin(liveT * 3) * 6;
      ctx.fillStyle = "#e76f51";
      ctx.beginPath();
      ctx.ellipse(foxX, 186, 13, 7, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(foxX - 11, 181, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#fff";
      ctx.beginPath();
      ctx.arc(foxX + 13, 184, 3.5, 0, Math.PI * 2);
      ctx.fill();
    }

    return {
      tagPt: { x: tagX, y: tagY + 5 },
      wheelPt: { x: wheelX, y: wheelY },
      wirePt: { x: (henX + wheelX) / 2, y: 158 },
      shakerPt: { x: henX - 18, y: henY - 8 },
      bellPt: { x: vaneX, y: vaneY - 12 }
    };
  }

  function drawLedgerOverlay(ctx, t) {
    const u = engine.easeSpring(clamp01((t - 18.0) / 0.6));
    ctx.save();
    ctx.translate(240, 134);
    ctx.scale(u, u);
    ctx.fillStyle = "#f4ede2";
    ctx.strokeStyle = "#6f4518";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(-84, -46, 168, 92, 6);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, -46);
    ctx.lineTo(0, 46);
    ctx.stroke();
    ctx.fillStyle = "#5c3d00";
    ctx.font = "bold 9px system-ui, sans-serif";
    ctx.fillText("V1.0 COOP LEDGER", -74, -28);
    ctx.font = "8px monospace";
    ctx.fillText("weather:", -74, -6);
    ctx.fillText("feeder:", -74, 16);
    const stampU = engine.easeSpring(clamp01((t - 18.7) / 0.5));
    if (stampU > 0.05) {
      ctx.fillStyle = "#2a9d8f";
      ctx.font = "bold 9px monospace";
      ctx.fillText("Sunny", 14, -6);
      ctx.fillText("false", 14, 16);
    }
    ctx.restore();
  }

  function drawChecklistOverlay(ctx, t) {
    const u = engine.easeSpring(clamp01((t - 20.6) / 0.55));
    ctx.save();
    ctx.translate(240, 128);
    ctx.scale(u, u);
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = "#264653";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(-62, -46, 124, 92, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#264653";
    ctx.fillRect(-20, -52, 40, 10);
    ctx.font = "bold 8px system-ui, sans-serif";
    ctx.fillText("REPLAY CHECK", -48, -26);
    const rows = ["Day 1: Match", "Day 2: Match", "Day 3: Match"];
    rows.forEach((row, i) => {
      const y = -6 + i * 18;
      ctx.fillStyle = "#333";
      ctx.font = "8px system-ui, sans-serif";
      ctx.fillText(row, -32, y);
      if (t > 21.1 + i * 0.35) {
        ctx.fillStyle = "#2a9d8f";
        ctx.font = "bold 10px system-ui, sans-serif";
        ctx.fillText("OK", -50, y);
      }
    });
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      drawBackdrop(ctx, t, liveT);
      const cam = getCamera(t);

      engine.withCamera(ctx, cam, () => {
        const isWired = t >= 5.0 && t < 12.8;
        const isDrift = t >= 7.6 && t < 12.8;
        const isFixed = t >= 12.8;

        const leftWheel = isFixed
          ? Math.floor(Math.max(0, t - 15.4) * 1.1) * 0.6
          : t * 0.45;
        const rightWheel = isDrift
          ? t * 4.2
          : leftWheel;

        const leftPts = drawCoopSide(ctx, 118, 0, t, liveT, {
          tagHighlight: t < 2.4,
          wheelHighlight: t >= 2.4 && t < 5.0,
          wheelAngle: leftWheel,
          henSpeed: 2.2,
          wired: isWired,
          wireHighlight: t >= 5.0 && t < 7.6,
          shaker: isFixed,
          shakerHighlight: t >= 12.8 && t < 15.4,
          bellActive: t >= 15.4 && t < 18.0,
          bellHighlight: t >= 15.4 && t < 18.0,
          goldenEgg: t >= 2.4 && !(t >= 10.2 && t < 12.8),
          rainAndFox: false
        });

        const rightPts = drawCoopSide(ctx, 362, 1, t, liveT, {
          tagHighlight: t < 2.4,
          wheelHighlight: false,
          wheelAngle: rightWheel,
          henSpeed: isDrift ? 8.5 : 2.5,
          wired: isWired,
          wireHighlight: false,
          shaker: isFixed,
          shakerHighlight: t >= 12.8 && t < 15.4,
          bellActive: t >= 15.4 && t < 18.0,
          bellHighlight: t >= 15.4 && t < 18.0,
          goldenEgg: !(t >= 10.2 && t < 12.8) && t >= 15.4,
          rainAndFox: t >= 10.2 && t < 12.8
        });

        // Beat-specific props & callouts
        if (t < 2.4) {
          drawCallout(ctx, "that's the starting seed", 240, 74, [leftPts.tagPt, rightPts.tagPt]);
        } else if (t < 5.0) {
          drawPill(ctx, 94, 72, "Tag · starting seed", "#fff", "#333", "#ccc");
          drawCallout(ctx, "that's the seeded RNG", 178, 76, [leftPts.wheelPt]);
        } else if (t < 7.6) {
          drawCallout(ctx, "that's wander sharing RNG", 156, 76, [leftPts.wirePt]);
        } else if (t < 10.2) {
          drawPill(ctx, 118, 56, "NORMAL FPS", "#e6f4ea", "#137333", "#34a853");
          drawPill(ctx, 362, 56, "FAST FPS (extra rolls)", "#fce8e6", "#c5221f", "#ea4335");
        } else if (t < 12.8) {
          drawPill(ctx, 118, 56, "Sunny + Golden Egg", "#fff7d6", "#5c3d00", "#e59c1b");
          drawPill(ctx, 362, 56, "Rain + Fox Raid", "#e8eaed", "#202124", "#5f6368");
        } else if (t < 15.4) {
          drawCallout(ctx, "that's Math.random", 240, 78, [leftPts.shakerPt, rightPts.shakerPt]);
        } else if (t < 18.0) {
          drawCallout(ctx, "that's nextDay", 240, 62, [leftPts.bellPt, rightPts.bellPt]);
        } else if (t < 20.6) {
          drawLedgerOverlay(ctx, t);
          drawCallout(ctx, "that's legacy save migration", 240, 64, [{ x: 240, y: 92 }]);
        } else {
          drawChecklistOverlay(ctx, t);
          drawCallout(ctx, "that's verify.mjs", 240, 56, [{ x: 240, y: 82 }]);
        }
      });

      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
