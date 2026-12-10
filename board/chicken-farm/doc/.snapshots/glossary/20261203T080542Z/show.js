export function mountShow(container, engine, meta) {
  const W = 480;
  const H = 270;
  const duration = 21.0;
  const beats = [
    { label: 'Mismatched Signs', start: 0, end: 2.5 },
    { label: 'Patchwork Fails', start: 2.5, end: 5.0 },
    { label: 'Sunny Baseline', start: 5.0, end: 7.5 },
    { label: 'Breezy Surge', start: 7.5, end: 10.0 },
    { label: 'Rainy Foraging', start: 10.0, end: 12.8 },
    { label: 'Cold Snap Chill', start: 12.8, end: 15.5 },
    { label: 'Feeder & 3x Gold', start: 15.5, end: 18.5 },
    { label: 'Henhouse Bundle', start: 18.5, end: 21.0 }
  ];

  const { clamp, lerp, smoothstep, easeSpring, boilOffset, withCamera, drawSafeHud, drawCoin, drawSparks, createRNG } = engine;
  const rng = createRNG(110);
  const raindrops = Array.from({ length: 28 }, () => ({
    x: rng() * W,
    y: rng() * 190,
    len: 8 + rng() * 7,
    spd: 140 + rng() * 60
  }));
  const flakes = Array.from({ length: 24 }, () => ({
    x: rng() * W,
    y: rng() * 195,
    r: 1.5 + rng() * 2,
    spd: 22 + rng() * 18,
    phase: rng() * Math.PI * 2
  }));

  function prog(t, a, b) {
    return clamp((t - a) / (b - a), 0, 1);
  }

  function drawEgg(ctx, x, y, r, isGold, liveT) {
    ctx.save();
    ctx.translate(x, y);
    if (isGold) {
      const pulse = 0.75 + 0.25 * Math.sin(liveT * 5);
      ctx.fillStyle = `rgba(255, 215, 64, ${0.22 * pulse})`;
      ctx.beginPath();
      ctx.arc(0, 0, r * 1.65, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = isGold ? '#fbbf24' : '#fef3c7';
    ctx.strokeStyle = isGold ? '#b45309' : '#d97706';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 0.78, r, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,0.65)';
    ctx.beginPath();
    ctx.ellipse(-r * 0.22, -r * 0.32, r * 0.18, r * 0.32, -0.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawHen(ctx, x, y, scale, shiverAmp, isCold, liveT) {
    const sx = shiverAmp > 0 ? boilOffset(liveT, 3, shiverAmp) : 0;
    const bob = Math.sin(liveT * 3.5) * 1.5;
    ctx.save();
    ctx.translate(x + sx, y + bob);
    ctx.scale(scale, scale);
    // Legs
    ctx.strokeStyle = '#d97706';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(-6, 12); ctx.lineTo(-6, 20);
    ctx.moveTo(6, 12); ctx.lineTo(6, 20);
    ctx.stroke();
    // Body
    ctx.fillStyle = isCold ? '#e2e8f0' : '#f8fafc';
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(0, 2, 18, 13, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Wing
    ctx.fillStyle = isCold ? '#cbd5e1' : '#e2e8f0';
    ctx.beginPath();
    ctx.ellipse(-2, 4, 9, 6, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Head & comb
    ctx.fillStyle = '#dc2626';
    ctx.beginPath();
    ctx.arc(13, -13, 3.5, 0, Math.PI * 2);
    ctx.arc(17, -12, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = isCold ? '#e2e8f0' : '#f8fafc';
    ctx.beginPath();
    ctx.arc(14, -6, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // Beak & eye
    ctx.fillStyle = '#f59e0b';
    ctx.beginPath();
    ctx.moveTo(21, -7); ctx.lineTo(28, -4); ctx.lineTo(21, -2);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = '#0f172a';
    ctx.beginPath();
    ctx.arc(16, -7.5, 1.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawSign(ctx, x, y, w, h, title, sub, bad, angle) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle || 0);
    ctx.fillStyle = '#78350f';
    ctx.fillRect(-3, 0, 6, h * 0.8 + 16);
    ctx.fillStyle = bad ? '#fef2f2' : '#fffbeb';
    ctx.strokeStyle = bad ? '#dc2626' : '#92400e';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(-w / 2, -h / 2, w, h, 5);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = bad ? '#991b1b' : '#451a03';
    ctx.font = 'bold 10px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(title, 0, -2);
    ctx.font = '600 9px system-ui, sans-serif';
    ctx.fillStyle = bad ? '#dc2626' : '#b45309';
    ctx.fillText(sub, 0, 11);
    ctx.restore();
  }

  function drawFeeder(ctx, x, y, fillLevel) {
    ctx.save();
    ctx.translate(x, y);
    // Copper hopper
    ctx.fillStyle = '#b45309';
    ctx.strokeStyle = '#451a03';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(-18, -28); ctx.lineTo(18, -28);
    ctx.lineTo(12, -4); ctx.lineTo(-12, -4);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Tray
    ctx.fillStyle = '#d97706';
    ctx.beginPath();
    ctx.roundRect(-22, -4, 44, 10, 4);
    ctx.fill();
    ctx.stroke();
    // Grain inside tray
    if (fillLevel > 0) {
      ctx.fillStyle = '#fde047';
      ctx.beginPath();
      ctx.ellipse(0, -4, 15 * fillLevel, 3.5, 0, Math.PI, 0);
      ctx.fill();
    }
    ctx.fillStyle = '#fef3c7';
    ctx.font = 'bold 8px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('AUTO-FEEDER', 0, -14);
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      // Determine weather palette blend
      const pSunny = smoothstep(4.8, 5.5, t) * (1 - smoothstep(7.3, 7.8, t));
      const pBreezy = smoothstep(7.3, 7.8, t) * (1 - smoothstep(9.8, 10.3, t));
      const pRainy = smoothstep(9.8, 10.3, t) * (1 - smoothstep(12.6, 13.1, t));
      const pCold = smoothstep(12.6, 13.1, t) * (1 - smoothstep(15.3, 15.8, t));
      const pGold = smoothstep(15.3, 15.8, t);

      let skyTop = '#7dd3fc';
      let skyBot = '#e0f2fe';
      let groundCol = '#86efac';
      if (pRainy > 0.2) {
        skyTop = '#64748b'; skyBot = '#cbd5e1'; groundCol = '#4d7c0f';
      } else if (pCold > 0.2) {
        skyTop = '#93c5fd'; skyBot = '#eff6ff'; groundCol = '#bae6fd';
      } else if (pBreezy > 0.2) {
        skyTop = '#38bdf8'; skyBot = '#fef9c3'; groundCol = '#4ade80';
      } else if (pSunny > 0.2 || pGold > 0.2) {
        skyTop = '#38bdf8'; skyBot = '#fef3c7'; groundCol = '#4ade80';
      }

      const skyGrad = ctx.createLinearGradient(0, 0, 0, 195);
      skyGrad.addColorStop(0, skyTop);
      skyGrad.addColorStop(1, skyBot);
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, W, H);

      // Camera choreography
      let camZoom = 1.0;
      let camX = W / 2;
      let camY = H / 2;
      if (t < 2.5) {
        const p = smoothstep(0, 2.5, t);
        camZoom = lerp(1.0, 1.12, p);
        camX = lerp(240, 220, p);
        camY = lerp(135, 145, p);
      } else if (t < 5.0) {
        const p = smoothstep(2.5, 5.0, t);
        camZoom = 1.12;
        camX = lerp(220, 285, p);
        camY = 140;
      } else if (t < 7.5) {
        const p = smoothstep(5.0, 7.5, t);
        camZoom = lerp(1.12, 1.04, p);
        camX = lerp(285, 240, p);
        camY = 135;
      } else if (t < 10.0) {
        const p = smoothstep(7.5, 10.0, t);
        camZoom = lerp(1.04, 1.14, p);
        camX = lerp(240, 290, p);
        camY = 130;
      } else if (t < 12.8) {
        const p = smoothstep(10.0, 12.8, t);
        camZoom = lerp(1.14, 1.16, p);
        camX = lerp(290, 210, p);
        camY = lerp(130, 158, p);
      } else if (t < 15.5) {
        const p = smoothstep(12.8, 15.5, t);
        camZoom = lerp(1.16, 1.18, p);
        camX = lerp(210, 175, p);
        camY = lerp(158, 145, p);
      } else if (t < 18.5) {
        const p = smoothstep(15.5, 18.5, t);
        camZoom = lerp(1.18, 1.12, p);
        camX = lerp(175, 265, p);
        camY = 140;
      } else {
        const p = smoothstep(18.5, 20.5, t);
        camZoom = lerp(1.12, 1.0, p);
        camX = lerp(265, 240, p);
        camY = lerp(140, 135, p);
      }

      withCamera(ctx, { x: camX, y: camY, zoom: camZoom }, () => {
        // Sun
        if (pRainy < 0.5 && pCold < 0.5) {
          const sunPulse = 1 + 0.06 * Math.sin(liveT * 2.5);
          ctx.fillStyle = '#fde047';
          ctx.beginPath();
          ctx.arc(72, 62, 18 * sunPulse, 0, Math.PI * 2);
          ctx.fill();
        }

        // Ground
        ctx.fillStyle = groundCol;
        ctx.fillRect(0, 185, W, 95);
        ctx.strokeStyle = 'rgba(0,0,0,0.12)';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(0, 185); ctx.lineTo(W, 185);
        ctx.stroke();

        // Barn silhouette on left
        ctx.fillStyle = '#b91c1c';
        ctx.strokeStyle = '#7f1d1d';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(35, 185); ctx.lineTo(35, 118); ctx.lineTo(75, 90); ctx.lineTo(115, 118); ctx.lineTo(115, 185);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#fef3c7';
        ctx.fillRect(62, 145, 26, 40);

        // Hen in yard
        const henShiver = pCold > 0.3 ? 2.4 : 0;
        drawHen(ctx, 165, 168, 1.05, henShiver, pCold > 0.3, liveT);

        // Beats 1 & 2: Mismatched signs & failing sticky note
        if (t < 5.0) {
          const shake = t < 2.5 ? boilOffset(liveT, 11, 0.05) : 0;
          drawSign(ctx, 250, 136, 92, 34, '"Windy?"', 'Pay: 1x coin', true, -0.08 + shake);
          drawEgg(ctx, 205, 176, 10, true, liveT);
          // Red X over coin
          drawCoin(ctx, 255, 175, 8, liveT);
          ctx.strokeStyle = '#dc2626';
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.moveTo(246, 166); ctx.lineTo(264, 184);
          ctx.moveTo(264, 166); ctx.lineTo(246, 184);
          ctx.stroke();

          if (t >= 2.5) {
            const peel = easeSpring(prog(t, 2.5, 3.6));
            // Inspector clipboard on right
            ctx.save();
            ctx.translate(345, 138);
            ctx.fillStyle = '#f8fafc';
            ctx.strokeStyle = '#475569';
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.roundRect(-34, -40, 68, 80, 6);
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = '#334155';
            ctx.font = 'bold 9px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('VERIFY.MJS', 0, -22);
            ctx.fillStyle = '#dc2626';
            ctx.font = 'bold 12px system-ui, sans-serif';
            ctx.fillText('MISMATCH!', 0, 4);
            ctx.restore();
            // Peeling sticky note
            ctx.save();
            ctx.translate(285 + peel * 18, 118 + peel * 22);
            ctx.rotate(peel * 0.45);
            ctx.fillStyle = '#fef08a';
            ctx.fillRect(-16, -12, 32, 24);
            ctx.fillStyle = '#854d0e';
            ctx.font = 'bold 8px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('3x??', 0, 3);
            ctx.restore();
          }
        }

        // Beat 3: Sunny baseline glossary stamp
        if (t >= 5.0 && t < 7.5) {
          const pop = easeSpring(prog(t, 5.0, 5.7));
          drawSign(ctx, 290, 134, 104 * pop, 38 * pop, 'SUNNY', 'Baseline: 1x', false, 0);
          drawEgg(ctx, 215, 176, 9, false, liveT);
          drawCoin(ctx, 290, 175, 9, liveT);
        }

        // Beat 4: Breezy +15% market surge
        if (t >= 7.5 && t < 10.0) {
          // Wind ribbons
          ctx.strokeStyle = 'rgba(255,255,255,0.75)';
          ctx.lineWidth = 2;
          for (let i = 0; i < 4; i++) {
            const wx = ((liveT * 180 + i * 110) % (W + 80)) - 60;
            const wy = 72 + i * 24;
            ctx.beginPath();
            ctx.moveTo(wx, wy);
            ctx.quadraticCurveTo(wx + 30, wy - 8, wx + 65, wy);
            ctx.stroke();
          }
          const pop = easeSpring(prog(t, 7.5, 8.2));
          drawSign(ctx, 305, 132, 112, 38, 'BREEZY', '+15% Market Surge', false, Math.sin(liveT * 6) * 0.04);
          drawCoin(ctx, 285, 174 - pop * 6, 9, liveT);
          drawCoin(ctx, 308, 174 - pop * 12, 9, liveT);
          drawCoin(ctx, 331, 174 - pop * 6, 9, liveT);
        }

        // Beat 5: Rainy worm foraging saves feed
        if (t >= 10.0 && t < 12.8) {
          ctx.strokeStyle = 'rgba(226, 232, 240, 0.75)';
          ctx.lineWidth = 1.4;
          for (const d of raindrops) {
            const dy = (d.y + liveT * d.spd) % 190;
            ctx.beginPath();
            ctx.moveTo(d.x, dy);
            ctx.lineTo(d.x - 4, dy + d.len);
            ctx.stroke();
          }
          drawSign(ctx, 320, 134, 112, 38, 'RAINY', 'Worms Save Feed', false, 0);
          // Worms wiggling out of dirt
          for (let i = 0; i < 3; i++) {
            const wx = 215 + i * 24;
            const wiggle = Math.sin(liveT * 7 + i) * 3;
            ctx.strokeStyle = '#fb7185';
            ctx.lineWidth = 3.2;
            ctx.lineCap = 'round';
            ctx.beginPath();
            ctx.moveTo(wx, 188);
            ctx.quadraticCurveTo(wx + wiggle, 178, wx - wiggle, 170);
            ctx.stroke();
          }
          // Full feed sack
          ctx.fillStyle = '#d6d3d1';
          ctx.strokeStyle = '#57534e';
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.roundRect(272, 158, 28, 28, 8);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#44403c';
          ctx.font = 'bold 8px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('FEED', 286, 175);
        }

        // Beat 6: Cold Snap chill
        if (t >= 12.8 && t < 15.5) {
          ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
          for (const f of flakes) {
            const fy = (f.y + liveT * f.spd) % 195;
            const fx = f.x + Math.sin(liveT * 2 + f.phase) * 8;
            ctx.beginPath();
            ctx.arc(fx, fy, f.r, 0, Math.PI * 2);
            ctx.fill();
          }
          drawSign(ctx, 310, 134, 112, 38, 'COLD SNAP', 'Yard Chill Active', false, 0);
        }

        // Beat 7: Auto-Feeder (45c) & 3x Golden Egg
        if (t >= 15.5 && t < 18.5) {
          const pDrop = easeSpring(prog(t, 15.5, 16.3));
          const feederY = lerp(90, 176, pDrop);
          drawFeeder(ctx, 248, feederY, pDrop);
          if (t < 16.5) {
            drawCoin(ctx, 248, lerp(65, 145, prog(t, 15.5, 16.2)), 8, liveT);
            ctx.fillStyle = '#92400e';
            ctx.font = 'bold 10px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('45c', 268, 128);
          }
          const eggPop = easeSpring(prog(t, 16.3, 17.2));
          drawEgg(ctx, 335, 174 - (1 - eggPop) * 18, 12 * eggPop, true, liveT);
          drawSparks(ctx, 335, 170, prog(t, 16.4, 17.8), '#fbbf24');
          // 3x Golden Basket label
          ctx.fillStyle = '#78350f';
          ctx.font = 'bold 11px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('3x GOLDEN EGG', 335, 144);
          ctx.font = '600 9px system-ui, sans-serif';
          ctx.fillStyle = '#b45309';
          ctx.fillText('Rate: 8% -> 16%', 248, 136);
        }

        // Beat 8: Henhouse Bundle (farm.html)
        if (t >= 18.5) {
          const pSeal = easeSpring(prog(t, 18.5, 19.5));
          drawFeeder(ctx, 242, 176, 1);
          drawEgg(ctx, 298, 174, 11, true, liveT);
          // Bundle frame & badges
          ctx.save();
          ctx.strokeStyle = '#0f766e';
          ctx.lineWidth = 3;
          ctx.setLineDash([8, 4]);
          ctx.strokeRect(24, 42, 432, 180);
          ctx.setLineDash([]);
          // Corner bundle pill
          ctx.translate(352, 92);
          ctx.scale(pSeal, pSeal);
          ctx.fillStyle = '#0f766e';
          ctx.beginPath();
          ctx.roundRect(-78, -32, 156, 64, 10);
          ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 11px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('HENHOUSE BUNDLE', 0, -10);
          ctx.font = '600 9px system-ui, sans-serif';
          ctx.fillStyle = '#ccfbf1';
          ctx.fillText('farm.html (22 IDs)', 0, 5);
          ctx.fillText('app.html + game.js + verify.mjs', 0, 19);
          ctx.restore();
        }
      });

      drawSafeHud(ctx, t, beats);
    }
  });
}
