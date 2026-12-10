export function mountShow(container, engine, meta) {
  const duration = 15.8;
  const beats = [
    { label: 'Hook: Gusty Wind & Surge', start: 0, end: 2.2, caption: 'Breezy day: +15% market surge', narration: 'Gusty wind hits the yard, and prices jump!' },
    { label: 'Catch: Mismatched Terms Clash', start: 2.2, end: 4.8, caption: 'Mismatched names break the yard', narration: 'One calls it Windy, another Breezy—the tallies clash!' },
    { label: 'Fix: Shared Master Glossary', start: 4.8, end: 7.5, caption: 'app.html, game.js, verify.mjs agree', narration: 'One shared glossary locks every name across the farm.' },
    { label: 'Four Deterministic Weathers', start: 7.5, end: 10.2, caption: '4 deterministic daily weather states', narration: 'Sunny, Breezy, Rainy, Cold Snap—each weather triggers exact rules.' },
    { label: 'Auto-Feeder & 3x Golden Eggs', start: 10.2, end: 13.0, caption: 'Auto-Feeder: 45 coins, 2x golden rate', narration: 'Forty-five coins buy the Auto-Feeder, doubling three-times Golden Eggs.' },
    { label: 'Payoff: Henhouse Bundle', start: 13.0, end: 15.8, caption: 'farm.html: 1 bundle, 22 matched IDs', narration: 'Sign, rules, and checks pack cleanly into one Henhouse bundle.' }
  ];

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const win = (t, a, b) => clamp01((t - a) / (b - a));
  const lerp = (a, b, p) => a + (b - a) * p;
  const easeOut = (p) => 1 - Math.pow(1 - clamp01(p), 3);

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
  }

  function drawSkyAndGround(ctx, skyTop, skyBot, groundTop, groundBot, liveT, windAmp, rainAmt, frostAmt) {
    const sg = ctx.createLinearGradient(0, 0, 0, 175);
    sg.addColorStop(0, skyTop);
    sg.addColorStop(1, skyBot);
    ctx.fillStyle = sg;
    ctx.fillRect(0, 0, 480, 180);

    // Sun or clouds
    if (rainAmt < 0.5 && frostAmt < 0.5) {
      ctx.save();
      ctx.fillStyle = 'rgba(255, 224, 102, 0.9)';
      ctx.beginPath();
      ctx.arc(415, 58, 18 + Math.sin(liveT * 2) * 1.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Drifting clouds
    ctx.fillStyle = rainAmt > 0.3 ? 'rgba(130, 148, 170, 0.85)' : 'rgba(255, 255, 255, 0.75)';
    for (let i = 0; i < 3; i++) {
      const cx = ((i * 170 + liveT * (10 + windAmp * 28)) % 560) - 40;
      const cy = 50 + (i % 2) * 18;
      ctx.beginPath();
      ctx.arc(cx, cy, 14, 0, Math.PI * 2);
      ctx.arc(cx + 14, cy - 4, 17, 0, Math.PI * 2);
      ctx.arc(cx + 30, cy, 13, 0, Math.PI * 2);
      ctx.fill();
    }

    // Rolling hill & yard ground
    const gg = ctx.createLinearGradient(0, 155, 0, 270);
    gg.addColorStop(0, groundTop);
    gg.addColorStop(1, groundBot);
    ctx.fillStyle = gg;
    ctx.beginPath();
    ctx.moveTo(-20, 172);
    ctx.quadraticCurveTo(130, 152, 260, 168);
    ctx.quadraticCurveTo(380, 180, 500, 160);
    ctx.lineTo(500, 280);
    ctx.lineTo(-20, 280);
    ctx.closePath();
    ctx.fill();

    // Wooden fence in background
    ctx.fillStyle = '#8b5a2b';
    ctx.fillRect(-10, 154, 500, 5);
    ctx.fillRect(-10, 166, 500, 5);
    for (let x = 20; x < 480; x += 48) {
      ctx.fillStyle = '#734820';
      ctx.fillRect(x, 144, 7, 34);
    }

    // Wind streaks
    if (windAmp > 0.05) {
      ctx.strokeStyle = 'rgba(255, 255, 255, ' + (0.45 * windAmp).toFixed(2) + ')';
      ctx.lineWidth = 2;
      for (let i = 0; i < 4; i++) {
        const wx = ((liveT * 180 + i * 130) % 540) - 60;
        const wy = 75 + i * 24;
        ctx.beginPath();
        ctx.moveTo(wx, wy);
        ctx.lineTo(wx + 42, wy - 4);
        ctx.stroke();
      }
    }

    // Rain drops
    if (rainAmt > 0.05) {
      ctx.strokeStyle = 'rgba(186, 230, 253, ' + (0.75 * rainAmt).toFixed(2) + ')';
      ctx.lineWidth = 1.6;
      for (let i = 0; i < 24; i++) {
        const rx = (i * 23 + (i % 3) * 11) % 480;
        const ry = ((liveT * 220 + i * 37) % 190) + 30;
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 4, ry + 11);
        ctx.stroke();
      }
    }

    // Frost sparkles
    if (frostAmt > 0.05) {
      ctx.fillStyle = 'rgba(224, 242, 254, ' + (0.8 * frostAmt).toFixed(2) + ')';
      for (let i = 0; i < 16; i++) {
        const fx = (i * 31 + Math.sin(liveT * 2 + i) * 8) % 480;
        const fy = ((liveT * 35 + i * 29) % 175) + 35;
        ctx.beginPath();
        ctx.arc(fx, fy, 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function drawHen(ctx, x, y, scale, flip, liveT, bodyColor, chill) {
    const shiver = chill > 0 ? engine.boilOffset(liveT, 11, 1.5 * chill) : 0;
    const bob = Math.sin(liveT * 4.5 + x * 0.05) * 1.8;
    ctx.save();
    ctx.translate(x + shiver, y + bob);
    ctx.scale(flip * scale, scale);

    // Legs
    ctx.strokeStyle = '#d97706';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(-5, 10); ctx.lineTo(-5, 19);
    ctx.moveTo(5, 10); ctx.lineTo(5, 19);
    ctx.stroke();

    // Tail
    ctx.fillStyle = bodyColor;
    ctx.beginPath();
    ctx.moveTo(-14, -2);
    ctx.lineTo(-24, -12);
    ctx.lineTo(-19, 3);
    ctx.closePath();
    ctx.fill();

    // Body
    ctx.beginPath();
    ctx.ellipse(0, 2, 16, 12, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#451a03';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Head & comb
    ctx.beginPath();
    ctx.arc(12, -8, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#ef4444';
    ctx.beginPath();
    ctx.arc(10, -17, 3.5, 0, Math.PI * 2);
    ctx.arc(14, -16, 3, 0, Math.PI * 2);
    ctx.fill();

    // Beak
    ctx.fillStyle = '#f59e0b';
    ctx.beginPath();
    ctx.moveTo(19, -9); ctx.lineTo(25, -7); ctx.lineTo(19, -5);
    ctx.closePath();
    ctx.fill();

    // Eye
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.arc(14, -10, 1.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  function drawEgg(ctx, x, y, r, isGolden, liveT, label) {
    ctx.save();
    ctx.translate(x, y);
    if (isGolden) {
      const g = ctx.createRadialGradient(-3, -4, 2, 0, 0, r * 1.4);
      g.addColorStop(0, '#fef08a');
      g.addColorStop(0.55, '#f59e0b');
      g.addColorStop(1, '#b45309');
      ctx.fillStyle = g;
    } else {
      ctx.fillStyle = '#fef3c7';
    }
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 0.78, r, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = isGolden ? '#78350f' : '#d97706';
    ctx.lineWidth = 1.6;
    ctx.stroke();

    if (isGolden) {
      for (let i = 0; i < 3; i++) {
        const a = liveT * 2.4 + i * 2.1;
        ctx.fillStyle = '#fef08a';
        ctx.beginPath();
        ctx.arc(Math.cos(a) * (r + 5), Math.sin(a) * (r + 4), 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    if (label) {
      ctx.fillStyle = '#1e293b';
      ctx.font = 'bold 10px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(label, 0, r + 13);
    }
    ctx.restore();
  }

  function drawSignboard(ctx, x, y, title, sub, isGood, isBad, shake) {
    ctx.save();
    ctx.translate(x + shake, y);
    ctx.fillStyle = '#6b4226';
    ctx.fillRect(-4, 0, 8, 52);
    ctx.fillStyle = isBad ? '#fee2e2' : isGood ? '#dcfce7' : '#fef3c7';
    ctx.strokeStyle = isBad ? '#dc2626' : isGood ? '#16a34a' : '#78350f';
    ctx.lineWidth = 2.2;
    roundRect(ctx, -50, -34, 100, 40, 6);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#1e293b';
    ctx.font = 'bold 11px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(title, 0, -16);
    ctx.font = 'bold 10px sans-serif';
    ctx.fillStyle = isBad ? '#b91c1c' : isGood ? '#15803d' : '#92400e';
    ctx.fillText(sub, 0, -2);
    ctx.restore();
  }

  function drawClipboard(ctx, x, y, line1, line2, isGood, isBad, shake) {
    ctx.save();
    ctx.translate(x + shake, y);
    ctx.fillStyle = '#92400e';
    roundRect(ctx, -44, -40, 88, 72, 6);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    roundRect(ctx, -38, -32, 76, 58, 3);
    ctx.fill();
    ctx.fillStyle = '#64748b';
    ctx.fillRect(-14, -44, 28, 10);

    ctx.fillStyle = '#1e293b';
    ctx.font = 'bold 10px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('verify.mjs', 0, -18);
    ctx.fillStyle = isBad ? '#dc2626' : isGood ? '#16a34a' : '#334155';
    ctx.font = 'bold 11px sans-serif';
    ctx.fillText(line1, 0, -2);
    ctx.fillText(line2, 0, 14);
    ctx.restore();
  }

  function drawGlossaryBook(ctx, x, y, openP) {
    ctx.save();
    ctx.translate(x, y);
    const w = lerp(24, 62, openP);
    ctx.fillStyle = '#78350f';
    roundRect(ctx, -w - 4, -28, w * 2 + 8, 52, 5);
    ctx.fill();
    ctx.fillStyle = '#fffbeb';
    roundRect(ctx, -w, -24, w - 2, 44, 3);
    ctx.fill();
    roundRect(ctx, 2, -24, w - 2, 44, 3);
    ctx.fill();
    ctx.strokeStyle = '#d97706';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(-w, -24, w - 2, 44);
    ctx.strokeRect(2, -24, w - 2, 44);
    if (openP > 0.6) {
      ctx.fillStyle = '#92400e';
      ctx.font = 'bold 9px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('GLOSSARY', -w / 2, -8);
      ctx.fillText('V1.1.0', -w / 2, 6);
      ctx.fillText('SHARED', w / 2, -8);
      ctx.fillText('TERMS', w / 2, 6);
    }
    ctx.restore();
  }

  function drawFeeder(ctx, x, y, activeP, liveT) {
    ctx.save();
    ctx.translate(x, y);
    // Hopper body
    ctx.fillStyle = activeP > 0.2 ? '#ef4444' : '#94a3b8';
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 2;
    roundRect(ctx, -20, -36, 40, 48, 4);
    ctx.fill();
    ctx.stroke();
    // Roof cap
    ctx.fillStyle = '#334155';
    ctx.beginPath();
    ctx.moveTo(-25, -36); ctx.lineTo(0, -52); ctx.lineTo(25, -36);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Tray
    ctx.fillStyle = '#d97706';
    roundRect(ctx, -28, 12, 56, 10, 3);
    ctx.fill();
    ctx.stroke();

    if (activeP > 0.3) {
      ctx.fillStyle = '#fde047';
      for (let i = 0; i < 6; i++) {
        const gy = ((liveT * 45 + i * 7) % 16) - 2;
        ctx.beginPath();
        ctx.arc(-8 + (i % 3) * 8, gy, 2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 9px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('FEEDER', 0, -12);
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      // Determine weather visuals for Beat 4 (7.5 - 10.2)
      let skyTop = '#38bdf8', skyBot = '#bae6fd', gTop = '#4ade80', gBot = '#15803d';
      let windAmp = 0, rainAmt = 0, frostAmt = 0, henChill = 0;
      let weatherLabel = 'Sunny';

      if (t < 2.2) {
        windAmp = easeOut(win(t, 0.2, 1.4));
        skyTop = '#0ea5e9'; skyBot = '#e0f2fe';
        weatherLabel = 'Breezy';
      } else if (t >= 7.5 && t < 10.2) {
        const wPhase = t - 7.5;
        if (wPhase < 0.65) {
          weatherLabel = 'Sunny';
        } else if (wPhase < 1.35) {
          weatherLabel = 'Breezy (+15%)';
          windAmp = 0.9;
          skyTop = '#0284c7'; skyBot = '#bae6fd';
        } else if (wPhase < 2.05) {
          weatherLabel = 'Rainy (Worms!)';
          rainAmt = 1;
          skyTop = '#475569'; skyBot = '#94a3b8';
          gTop = '#22c55e'; gBot = '#166534';
        } else {
          weatherLabel = 'Cold Snap';
          frostAmt = 1; henChill = 1;
          skyTop = '#1e3a8a'; skyBot = '#bfdbfe';
          gTop = '#a5f3fc'; gBot = '#0284c7';
        }
      }

      // Full-bleed background BEFORE camera
      drawSkyAndGround(ctx, skyTop, skyBot, gTop, gBot, liveT, windAmp, rainAmt, frostAmt);

      // Camera choreography
      let camX = 240, camY = 135, zoom = 1.0;
      if (t < 2.2) {
        const p = win(t, 0, 2.2);
        zoom = lerp(1.04, 1.12, p);
        camY = 140;
      } else if (t < 4.8) {
        zoom = 1.16;
        camY = 132;
      } else if (t < 7.5) {
        const p = easeOut(win(t, 4.8, 6.2));
        zoom = lerp(1.18, 1.10, p);
        camY = 128;
      } else if (t < 10.2) {
        zoom = 1.06;
        camY = 135;
      } else if (t < 13.0) {
        const p = easeOut(win(t, 10.2, 11.4));
        camX = lerp(240, 265, p);
        camY = lerp(135, 148, p);
        zoom = lerp(1.06, 1.20, p);
      } else {
        const p = easeOut(win(t, 13.0, 14.2));
        camX = lerp(265, 240, p);
        camY = lerp(148, 135, p);
        zoom = lerp(1.20, 1.0, p);
      }

      ctx.save();
      ctx.translate(240, 135);
      ctx.scale(zoom, zoom);
      ctx.translate(-camX, -camY);

      // Scene 1: Hook (0..2.2)
      if (t < 2.2) {
        drawHen(ctx, 175, 174, 1.15, 1, liveT, '#f59e0b', 0);
        const eggP = easeOut(win(t, 0.5, 1.3));
        if (eggP > 0) {
          drawEgg(ctx, 135, lerp(165, 185, eggP), 13, true, liveT, '3x');
        }
        const tagP = easeOut(win(t, 0.8, 1.6));
        if (tagP > 0) {
          ctx.save();
          ctx.translate(315, lerp(155, 125, tagP));
          ctx.fillStyle = '#fef08a';
          ctx.strokeStyle = '#b45309';
          ctx.lineWidth = 2;
          roundRect(ctx, -56, -20, 112, 40, 8);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#78350f';
          ctx.font = 'bold 12px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('Breezy: +15%', 0, 5);
          ctx.restore();
        }
      }
      // Scene 2 & 3: Mismatch -> Shared Glossary Fix (2.2..7.5)
      else if (t < 7.5) {
        const isFixing = t >= 4.8;
        const fixP = easeOut(win(t, 5.2, 6.4));
        const clashShake = !isFixing ? engine.boilOffset(liveT, 3, 3.0) : 0;

        drawSignboard(
          ctx, 135, 168,
          isFixing && fixP > 0.5 ? 'Breezy' : 'WINDY?',
          isFixing && fixP > 0.5 ? 'app.html OK' : 'app.html',
          isFixing && fixP > 0.5,
          !isFixing,
          clashShake
        );

        drawClipboard(
          ctx, 345, 158,
          isFixing && fixP > 0.5 ? 'Breezy' : 'Breezy?',
          isFixing && fixP > 0.5 ? 'Golden 3x' : '1x Egg?!',
          isFixing && fixP > 0.5,
          !isFixing,
          -clashShake
        );

        if (!isFixing) {
          // Red clash bolt
          ctx.strokeStyle = '#ef4444';
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(205, 135); ctx.lineTo(235, 125); ctx.lineTo(225, 145); ctx.lineTo(270, 130);
          ctx.stroke();
          ctx.fillStyle = '#dc2626';
          ctx.font = 'bold 13px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('CLASH!', 240, 112);
        } else {
          const bookP = easeOut(win(t, 4.8, 5.6));
          drawGlossaryBook(ctx, 240, 96, bookP);
          if (fixP > 0.2) {
            ctx.strokeStyle = 'rgba(245, 158, 11, ' + (0.85 * fixP).toFixed(2) + ')';
            ctx.lineWidth = 2.5;
            ctx.beginPath();
            ctx.moveTo(200, 102); ctx.lineTo(145, 132);
            ctx.moveTo(280, 102); ctx.lineTo(335, 122);
            ctx.stroke();
          }
        }
      }
      // Scene 4: Four Deterministic Weathers (7.5..10.2)
      else if (t < 10.2) {
        drawHen(ctx, 185, 178, 1.1, 1, liveT, '#d97706', henChill);
        drawHen(ctx, 295, 178, 1.05, -1, liveT, '#fef3c7', henChill);

        // Worms pop up on Rainy
        if (rainAmt > 0.5) {
          ctx.strokeStyle = '#f472b6';
          ctx.lineWidth = 3.5;
          ctx.beginPath();
          ctx.moveTo(230, 195); ctx.quadraticCurveTo(238, 180, 246, 194);
          ctx.moveTo(255, 198); ctx.quadraticCurveTo(262, 184, 270, 196);
          ctx.stroke();
        }

        // Weather badge
        ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
        roundRect(ctx, 155, 62, 170, 34, 8);
        ctx.fill();
        ctx.fillStyle = '#fde047';
        ctx.font = 'bold 13px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(weatherLabel, 240, 84);
      }
      // Scene 5: Auto-Feeder & 3x Golden Eggs (10.2..13.0)
      else if (t < 13.0) {
        const buyP = easeOut(win(t, 10.4, 11.4));
        drawHen(ctx, 180, 178, 1.15, 1, liveT, '#b45309', 0);
        drawFeeder(ctx, 315, 175, buyP, liveT);

        // 45 coin badge dropping into feeder
        if (buyP > 0 && buyP < 0.95) {
          ctx.fillStyle = '#f59e0b';
          ctx.beginPath();
          ctx.arc(315, lerp(80, 130, buyP), 13, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = '#451a03';
          ctx.font = 'bold 10px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('45', 315, lerp(84, 134, buyP));
        }

        const eggP = easeOut(win(t, 11.2, 12.2));
        if (eggP > 0) {
          drawEgg(ctx, 235, 184, 13 * eggP, true, liveT, '3x Gold');
        }
        if (buyP > 0.6) {
          ctx.fillStyle = 'rgba(15, 23, 42, 0.82)';
          roundRect(ctx, 245, 78, 145, 28, 6);
          ctx.fill();
          ctx.fillStyle = '#86efac';
          ctx.font = 'bold 11px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('Golden Rate: 8% -> 16%', 317, 96);
        }
      }
      // Scene 6: Payoff Henhouse Bundle (13.0..15.8)
      else {
        const packP = easeOut(win(t, 13.0, 14.5));
        const crateX = 240, crateY = 162;

        // Three components sliding into crate
        if (packP < 0.95) {
          ctx.globalAlpha = 1 - packP * 0.7;
          drawSignboard(ctx, lerp(100, crateX, packP), 160, 'app.html', 'UI', true, false, 0);
          drawGlossaryBook(ctx, lerp(240, crateX, packP), lerp(82, crateY, packP), 1);
          drawClipboard(ctx, lerp(380, crateX, packP), 156, 'verify.mjs', 'PASS', true, false, 0);
          ctx.globalAlpha = 1;
        }

        // Henhouse Bundle crate
        const s = lerp(0.7, 1.05, packP);
        ctx.save();
        ctx.translate(crateX, crateY);
        ctx.scale(s, s);
        ctx.fillStyle = '#b45309';
        ctx.strokeStyle = '#451a03';
        ctx.lineWidth = 2.5;
        roundRect(ctx, -78, -36, 156, 72, 8);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#fef3c7';
        roundRect(ctx, -64, -22, 128, 44, 4);
        ctx.fill();
        ctx.fillStyle = '#1e293b';
        ctx.font = 'bold 13px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('farm.html', 0, -3);
        ctx.fillStyle = '#15803d';
        ctx.font = 'bold 10px sans-serif';
        ctx.fillText('22 IDs LOCKED', 0, 14);
        ctx.restore();
      }

      ctx.restore();

      if (typeof engine.drawSafeHud === 'function') {
        engine.drawSafeHud(ctx, t, beats);
      }
    }
  });
}
