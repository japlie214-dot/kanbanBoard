export function mountShow(container, engine, meta) {
  const W = 480;
  const H = 270;
  const duration = 15.5;
  const beats = [
    { label: 'Mismatched Farmstand', start: 0, end: 2.5, caption: 'Mismatched names jam the morning crate' },
    { label: 'Why Loose Notes Leak', start: 2.5, end: 5.0, caption: 'Guessing words breaks signs, eggs, and crates' },
    { label: 'Four Locked Weathers', start: 5.0, end: 7.8, caption: 'Sunny, Breezy (+15%), Rainy (worms), Cold Snap' },
    { label: 'Golden Egg = 3x', start: 7.8, end: 10.4, caption: 'Golden Eggs pay 3x into the gold basket' },
    { label: 'Auto-Feeder Upgrade', start: 10.4, end: 13.0, caption: '45 coins doubles golden eggs & slows chill' },
    { label: 'Packed Crate Verified', start: 13.0, end: 15.5, caption: 'All 22 tagged parts lock into one crate' }
  ];

  const rng = engine.createRNG(110);
  const clouds = Array.from({ length: 5 }, (_, i) => ({
    x: 40 + i * 95 + rng() * 24,
    y: 44 + (i % 2) * 18 + rng() * 8,
    s: 0.75 + rng() * 0.4,
    speed: 6 + rng() * 5
  }));
  const rainDrops = Array.from({ length: 18 }, () => ({
    x: rng() * 110,
    y: rng() * 90,
    len: 5 + rng() * 4
  }));

  const clamp01 = (v) => engine.clamp(v, 0, 1);

  function drawCloud(ctx, x, y, s, alpha) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(s, s);
    ctx.fillStyle = `rgba(255, 255, 255, ${alpha})`;
    ctx.beginPath();
    ctx.arc(0, 0, 11, 0, Math.PI * 2);
    ctx.arc(11, -3, 13, 0, Math.PI * 2);
    ctx.arc(23, 0, 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawHen(ctx, x, y, scale, facing, chill, liveT, seed) {
    const bob = Math.sin(liveT * 4.5 + seed) * 1.4;
    const shiver = chill ? engine.boilOffset(liveT * 3.2, seed + 9, 1.5) : 0;
    ctx.save();
    ctx.translate(x + shiver, y + bob);
    ctx.scale(facing * scale, scale);
    // body
    ctx.fillStyle = chill ? '#dce8f5' : '#f5d29b';
    ctx.strokeStyle = '#6b4226';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.ellipse(0, 0, 13, 10, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // tail
    ctx.fillStyle = '#d98c46';
    ctx.beginPath();
    ctx.moveTo(-11, -2);
    ctx.lineTo(-18, -9);
    ctx.lineTo(-14, 2);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // head
    ctx.fillStyle = chill ? '#e6eff8' : '#fae1b8';
    ctx.beginPath();
    ctx.arc(10, -8, 6.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // comb
    ctx.fillStyle = '#d9483b';
    ctx.beginPath();
    ctx.arc(9, -15, 2.6, 0, Math.PI * 2);
    ctx.arc(12, -14.5, 2.4, 0, Math.PI * 2);
    ctx.fill();
    // beak
    ctx.fillStyle = '#f2a922';
    ctx.beginPath();
    ctx.moveTo(16, -9);
    ctx.lineTo(21, -7);
    ctx.lineTo(16, -5);
    ctx.closePath();
    ctx.fill();
    // eye
    ctx.fillStyle = '#2b1d14';
    ctx.beginPath();
    ctx.arc(12, -9, 1.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawEgg(ctx, x, y, r, golden, glowT) {
    ctx.save();
    ctx.translate(x, y);
    if (golden) {
      ctx.shadowColor = 'rgba(255, 200, 40, 0.85)';
      ctx.shadowBlur = 8 + Math.sin(glowT * 6) * 3;
    }
    const grad = ctx.createRadialGradient(-r * 0.25, -r * 0.3, r * 0.15, 0, 0, r * 1.2);
    if (golden) {
      grad.addColorStop(0, '#fff7b2');
      grad.addColorStop(0.55, '#f7c12c');
      grad.addColorStop(1, '#c97e0a');
    } else {
      grad.addColorStop(0, '#fffdf5');
      grad.addColorStop(1, '#e8dcc8');
    }
    ctx.fillStyle = grad;
    ctx.strokeStyle = golden ? '#8f5504' : '#9c8a72';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 0.78, r, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  function drawCoinBadge(ctx, x, y, r, text) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#f7c12c';
    ctx.strokeStyle = '#8f5504';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#6b3e02';
    ctx.font = 'bold 9px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 0, 0.5);
    ctx.restore();
  }

  function drawPerson(ctx, x, y, hatColor, shirtColor, label, shakeX) {
    ctx.save();
    ctx.translate(x + shakeX, y);
    // torso
    ctx.fillStyle = shirtColor;
    ctx.strokeStyle = '#3b2818';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(-10, -2, 20, 22, 5);
    ctx.fill();
    ctx.stroke();
    // head
    ctx.fillStyle = '#f6cca5';
    ctx.beginPath();
    ctx.arc(0, -11, 8.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    // hat
    ctx.fillStyle = hatColor;
    ctx.beginPath();
    ctx.roundRect(-10, -21, 20, 6, 3);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.roundRect(-7, -27, 14, 7, 3);
    ctx.fill();
    ctx.stroke();
    // label
    if (label) {
      ctx.fillStyle = 'rgba(34, 24, 16, 0.86)';
      ctx.font = 'bold 8px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(label, 0, 30);
    }
    ctx.restore();
  }

  function drawAlmanac(ctx, x, y, scale, openAmt) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.fillStyle = '#7c3f1d';
    ctx.strokeStyle = '#3d1d0a';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.roundRect(-24, -17, 48, 34, 4);
    ctx.fill();
    ctx.stroke();
    if (openAmt > 0.1) {
      ctx.fillStyle = '#fff9e6';
      ctx.beginPath();
      ctx.roundRect(-20, -13, 40, 26, 2);
      ctx.fill();
      ctx.fillStyle = '#7c3f1d';
      ctx.font = 'bold 7.5px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('ALMANAC', 0, -3);
      ctx.fillStyle = '#b45309';
      ctx.font = 'bold 6.5px system-ui, sans-serif';
      ctx.fillText('7 RULES', 0, 7);
    } else {
      ctx.fillStyle = '#f7c12c';
      ctx.font = 'bold 8px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('ALMANAC', 0, 3);
    }
    ctx.restore();
  }

  function drawCrate(ctx, x, y, w, h, packedCount, verified) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#c88a4b';
    ctx.strokeStyle = '#5c3716';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(-w / 2, -h / 2, w, h, 4);
    ctx.fill();
    ctx.stroke();
    // slats
    ctx.strokeStyle = '#7a4b21';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(-w / 2 + 4, -h / 6);
    ctx.lineTo(w / 2 - 4, -h / 6);
    ctx.moveTo(-w / 2 + 4, h / 6);
    ctx.lineTo(w / 2 - 4, h / 6);
    ctx.stroke();
    // tag count
    ctx.fillStyle = '#fff8e7';
    ctx.beginPath();
    ctx.roundRect(-24, -10, 48, 20, 3);
    ctx.fill();
    ctx.fillStyle = '#3b2410';
    ctx.font = 'bold 9px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${packedCount}/22`, 0, 0.5);
    if (verified) {
      ctx.fillStyle = '#16a34a';
      ctx.beginPath();
      ctx.arc(w / 2 - 4, -h / 2 + 4, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(w / 2 - 9, -h / 2 + 4);
      ctx.lineTo(w / 2 - 5, -h / 2 + 8);
      ctx.lineTo(w / 2 + 2, -h / 2);
      ctx.stroke();
    }
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      // 1. Full-bleed sky & meadow backdrop painted BEFORE camera transform
      const skyGrad = ctx.createLinearGradient(0, 0, 0, H);
      skyGrad.addColorStop(0, '#8ad2f5');
      skyGrad.addColorStop(0.62, '#d9f2fc');
      skyGrad.addColorStop(0.63, '#88c962');
      skyGrad.addColorStop(1, '#5a9e3b');
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, W, H);

      // Drifting ambient clouds
      for (const c of clouds) {
        const cx = ((c.x + liveT * c.speed) % (W + 70)) - 35;
        drawCloud(ctx, cx, c.y, c.s, 0.85);
      }

      // Rolling distant hill
      ctx.fillStyle = '#73b84f';
      ctx.beginPath();
      ctx.moveTo(0, 175);
      ctx.quadraticCurveTo(130, 150, 260, 170);
      ctx.quadraticCurveTo(380, 186, W, 162);
      ctx.lineTo(W, H);
      ctx.lineTo(0, H);
      ctx.closePath();
      ctx.fill();

      // Camera choreography
      let camX = 240;
      let camY = 135;
      let camZoom = 1.0;
      if (t < 2.5) {
        const p = clamp01(t / 2.5);
        camX = 240 + engine.boilOffset(liveT * 4, 3, 1.5) * (1 - p * 0.4);
        camZoom = 1.04;
      } else if (t < 5.0) {
        const p = engine.smoothstep(2.5, 4.2, t);
        camZoom = engine.lerp(1.04, 1.15, p);
        camY = engine.lerp(135, 145, p);
      } else if (t < 7.8) {
        const p = engine.smoothstep(5.0, 5.8, t);
        camZoom = engine.lerp(1.15, 1.05, p);
        camY = engine.lerp(145, 128, p);
      } else if (t < 10.4) {
        const p = engine.smoothstep(7.8, 8.6, t);
        camX = engine.lerp(240, 200, p);
        camY = engine.lerp(128, 152, p);
        camZoom = engine.lerp(1.05, 1.2, p);
      } else if (t < 13.0) {
        const p = engine.smoothstep(10.4, 11.2, t);
        camX = engine.lerp(200, 292, p);
        camY = engine.lerp(152, 148, p);
        camZoom = engine.lerp(1.2, 1.18, p);
      } else {
        const p = engine.smoothstep(13.0, 14.0, t);
        camX = engine.lerp(292, 240, p);
        camY = engine.lerp(148, 135, p);
        camZoom = engine.lerp(1.18, 1.0, p);
      }

      engine.withCamera(ctx, { x: camX, y: camY, zoom: camZoom }, () => {
        // Over-drawn ground strip so camera pans never clip
        ctx.fillStyle = '#62a642';
        ctx.fillRect(-60, 180, W + 120, 130);

        // Wooden farmstand awning on left
        ctx.fillStyle = '#8b5a2b';
        ctx.fillRect(42, 132, 6, 56);
        ctx.fillRect(108, 132, 6, 56);
        ctx.fillStyle = '#d9483b';
        ctx.strokeStyle = '#6b1d16';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.roundRect(36, 118, 84, 18, 4);
        ctx.fill();
        ctx.stroke();

        // Red barn coop on right
        ctx.fillStyle = '#b9382c';
        ctx.strokeStyle = '#5c1812';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(356, 140);
        ctx.lineTo(395, 112);
        ctx.lineTo(434, 140);
        ctx.lineTo(434, 188);
        ctx.lineTo(356, 188);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#472512';
        ctx.fillRect(384, 156, 22, 32);

        // Center wooden worktable
        ctx.fillStyle = '#a46936';
        ctx.strokeStyle = '#4d2c11';
        ctx.lineWidth = 1.6;
        ctx.fillRect(185, 174, 110, 10);
        ctx.strokeRect(185, 174, 110, 10);
        ctx.fillRect(195, 184, 8, 22);
        ctx.fillRect(277, 184, 8, 22);

        // BEAT 1 (0 - 2.5s): Mismatched Farmstand
        if (t < 2.5) {
          const jiggle = engine.boilOffset(liveT * 5, 12, 2.2);
          drawPerson(ctx, 76, 166, '#d9483b', '#3b82f6', 'Sign Painter', jiggle * 0.5);
          drawPerson(ctx, 324, 166, '#eab308', '#16a34a', 'Coop Keeper', -jiggle * 0.5);
          drawPerson(ctx, 240, 152, '#1e293b', '#475569', 'Inspector', 0);

          // Conflicting wooden signs
          ctx.save();
          ctx.translate(82, 92);
          ctx.rotate(-0.08 + jiggle * 0.02);
          ctx.fillStyle = '#fde68a';
          ctx.strokeStyle = '#92400e';
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.roundRect(-34, -12, 68, 24, 4);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#b91c1c';
          ctx.font = 'bold 10px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('WINDY?!', 0, 0);
          ctx.restore();

          ctx.save();
          ctx.translate(324, 100);
          ctx.rotate(0.06 - jiggle * 0.02);
          ctx.fillStyle = '#dcfce7';
          ctx.strokeStyle = '#166534';
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.roundRect(-34, -12, 68, 24, 4);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#166534';
          ctx.font = 'bold 10px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('BREEZY!', 0, 0);
          ctx.restore();

          // Golden egg bouncing off wrong 1x basket
          const bounce = Math.abs(Math.sin(liveT * 5.2)) * 22;
          drawEgg(ctx, 200 + Math.sin(liveT * 3) * 14, 162 - bounce, 9, true, liveT);
          drawCrate(ctx, 240, 198, 66, 36, 14, false);
        }

        // BEAT 2 (2.5 - 5.0s): Loose Notes Leak -> Almanac Slams Down
        if (t >= 2.5 && t < 5.0) {
          const slamP = clamp01((t - 3.3) / 0.45);
          const slamScale = engine.easeSpring(slamP);
          // Floating loose scraps scattering
          for (let i = 0; i < 4; i++) {
            const drift = clamp01((t - 3.3) / 1.2);
            const sx = 175 + i * 42 + (i - 1.5) * drift * 55;
            const sy = 128 + Math.sin(liveT * 4 + i) * 6 - drift * 35;
            ctx.save();
            ctx.translate(sx, sy);
            ctx.rotate((i - 1.5) * 0.25 + drift * 0.6);
            ctx.globalAlpha = 1 - drift;
            ctx.fillStyle = '#fef3c7';
            ctx.strokeStyle = '#b45309';
            ctx.lineWidth = 1.2;
            ctx.fillRect(-16, -9, 32, 18);
            ctx.strokeRect(-16, -9, 32, 18);
            ctx.fillStyle = '#991b1b';
            ctx.font = 'bold 7px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('GUESS', 0, 2);
            ctx.restore();
          }

          if (slamP > 0) {
            const dropY = engine.lerp(76, 158, slamScale);
            drawAlmanac(ctx, 240, dropY, 0.9 + slamScale * 0.25, clamp01((t - 3.9) / 0.5));
          }
        }

        // BEAT 3 (5.0 - 7.8s): Four Locked Weathers
        if (t >= 5.0 && t < 7.8) {
          drawAlmanac(ctx, 240, 162, 0.85, 1);
          const cards = [
            { name: 'Sunny', sub: 'Baseline', x: 102, bg: '#fef3c7', border: '#d97706' },
            { name: 'Breezy', sub: '+15% Price', x: 194, bg: '#e0f2fe', border: '#0284c7' },
            { name: 'Rainy', sub: '45% Worms', x: 286, bg: '#dbeafe', border: '#1d4ed8' },
            { name: 'Cold Snap', sub: 'Yard Chill', x: 378, bg: '#e2e8f0', border: '#475569' }
          ];
          cards.forEach((c, idx) => {
            const pop = engine.easeSpring(clamp01((t - (5.05 + idx * 0.45)) / 0.4));
            if (pop <= 0.01) return;
            ctx.save();
            ctx.translate(c.x, 94);
            ctx.scale(pop, pop);
            ctx.fillStyle = c.bg;
            ctx.strokeStyle = c.border;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.roundRect(-38, -32, 76, 64, 8);
            ctx.fill();
            ctx.stroke();
            // Icon
            if (idx === 0) {
              ctx.fillStyle = '#f59e0b';
              ctx.beginPath();
              ctx.arc(0, -10, 10, 0, Math.PI * 2);
              ctx.fill();
            } else if (idx === 1) {
              ctx.strokeStyle = '#0284c7';
              ctx.lineWidth = 2;
              ctx.beginPath();
              ctx.moveTo(-16, -12);
              ctx.quadraticCurveTo(0, -18, 12, -10);
              ctx.moveTo(-12, -5);
              ctx.quadraticCurveTo(4, -8, 16, -4);
              ctx.stroke();
            } else if (idx === 2) {
              ctx.strokeStyle = '#2563eb';
              ctx.lineWidth = 1.6;
              for (let r = 0; r < 3; r++) {
                const ry = ((liveT * 28 + r * 6) % 14) - 18;
                ctx.beginPath();
                ctx.moveTo(-10 + r * 10, ry);
                ctx.lineTo(-12 + r * 10, ry + 5);
                ctx.stroke();
              }
              // Pink worm
              ctx.strokeStyle = '#ec4899';
              ctx.lineWidth = 3;
              ctx.lineCap = 'round';
              ctx.beginPath();
              ctx.moveTo(-8, -2);
              ctx.quadraticCurveTo(0, -6, 8, -2);
              ctx.stroke();
            } else {
              ctx.strokeStyle = '#334155';
              ctx.lineWidth = 1.8;
              for (let a = 0; a < 3; a++) {
                ctx.save();
                ctx.translate(0, -10);
                ctx.rotate((a * Math.PI) / 3);
                ctx.beginPath();
                ctx.moveTo(-9, 0);
                ctx.lineTo(9, 0);
                ctx.stroke();
                ctx.restore();
              }
            }
            ctx.fillStyle = '#1e293b';
            ctx.font = 'bold 9.5px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText(c.name, 0, 12);
            ctx.fillStyle = c.border;
            ctx.font = 'bold 8px system-ui, sans-serif';
            ctx.fillText(c.sub, 0, 24);
            ctx.restore();
          });
        }

        // BEAT 4 (7.8 - 10.4s): Golden Egg = 3x
        if (t >= 7.8 && t < 10.4) {
          drawHen(ctx, 136, 170, 1.15, 1, false, liveT, 4);
          // Gold-trimmed basket
          ctx.fillStyle = '#b45309';
          ctx.strokeStyle = '#facc15';
          ctx.lineWidth = 2.4;
          ctx.beginPath();
          ctx.roundRect(216, 162, 54, 28, 6);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#fef08a';
          ctx.font = 'bold 8.5px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('GOLD 3x', 243, 179);

          const arcP = clamp01((t - 8.1) / 1.1);
          const ex = engine.lerp(150, 243, arcP);
          const ey = engine.lerp(172, 160, arcP) - Math.sin(arcP * Math.PI) * 44;
          drawEgg(ctx, ex, ey, 10, true, liveT);

          if (arcP >= 0.85) {
            const pop = engine.easeSpring(clamp01((t - 9.0) / 0.45));
            for (let c = 0; c < 3; c++) {
              drawCoinBadge(ctx, 223 + c * 20, 146 - pop * 22 - (c === 1 ? 6 : 0), 9.5, '1x');
            }
            ctx.fillStyle = '#b45309';
            ctx.font = 'bold 12px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('3x VALUE!', 243, 104);
          }
        }

        // BEAT 5 (10.4 - 13.0s): Auto-Feeder Upgrade (45 coins)
        if (t >= 10.4 && t < 13.0) {
          // Brass Auto-Feeder Hopper
          ctx.save();
          ctx.translate(292, 152);
          ctx.fillStyle = '#d97706';
          ctx.strokeStyle = '#78350f';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(-22, -26);
          ctx.lineTo(22, -26);
          ctx.lineTo(14, 14);
          ctx.lineTo(-14, 14);
          ctx.closePath();
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#fef3c7';
          ctx.font = 'bold 8px system-ui, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('FEEDER', 0, -8);
          ctx.restore();

          // 45 coin drop
          const coinP = clamp01((t - 10.6) / 0.7);
          if (coinP < 1) {
            drawCoinBadge(ctx, 292, engine.lerp(82, 126, coinP), 11, '45');
          } else {
            const boostP = engine.easeSpring(clamp01((t - 11.3) / 0.5));
            drawHen(ctx, 224, 174, 1.05, 1, false, liveT, 7);
            drawHen(ctx, 356, 174, 1.05, -1, false, liveT, 11);
            drawEgg(ctx, 248, 174 - Math.sin(liveT * 4) * 3, 7.5, true, liveT);
            drawEgg(ctx, 332, 174 - Math.cos(liveT * 4) * 3, 7.5, true, liveT);
            ctx.save();
            ctx.translate(292, 98);
            ctx.scale(boostP, boostP);
            ctx.fillStyle = '#fef3c7';
            ctx.strokeStyle = '#d97706';
            ctx.lineWidth = 1.6;
            ctx.beginPath();
            ctx.roundRect(-54, -14, 108, 28, 6);
            ctx.fill();
            ctx.stroke();
            ctx.fillStyle = '#92400e';
            ctx.font = 'bold 9px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText('45c -> 16% GOLD!', 0, 0);
            ctx.restore();
          }
        }

        // BEAT 6 (13.0 - 15.5s): Packed Crate Verified (22/22)
        if (t >= 13.0) {
          const packP = clamp01((t - 13.0) / 1.0);
          const count = Math.min(22, Math.round(14 + packP * 8));
          const verified = t >= 14.1;
          drawPerson(ctx, 96, 166, '#d9483b', '#3b82f6', 'Sign Painter', 0);
          drawPerson(ctx, 384, 166, '#eab308', '#16a34a', 'Coop Keeper', 0);
          drawPerson(ctx, 166, 164, '#1e293b', '#475569', 'Inspector', 0);
          drawCrate(ctx, 250, 172, 82, 46, count, verified);
          drawAlmanac(ctx, 250, 122, 0.72, 1);
          drawHen(ctx, 326, 178, 0.95, -1, false, liveT, 2);
          drawEgg(ctx, 306, 184, 7.5, true, liveT);
          if (verified) {
            ctx.fillStyle = '#15803d';
            ctx.font = 'bold 11px system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('BUNDLE VERIFIED!', 250, 86);
          }
        }
      });

      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
