export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: '1. Seeded Replay Lock',
      start: 0,
      end: 5.5,
      caption: 'Same seed + actions lock twin node:vm runs',
      narration: 'Without a shared seed, two runs drift apart. Locking qa-seed-1 keeps both VM replays identical.'
    },
    {
      label: '2. Weather & 3x Gold',
      start: 5.5,
      end: 11.5,
      caption: 'Sunny, Breezy +15%, Rainy forage, Cold Snap + 3x gold',
      narration: 'Each day rolls Sunny, Breezy plus fifteen percent, Rainy worm forage, or Cold Snap, while rare golden eggs score triple.'
    },
    {
      label: '3. 45c Auto-Feeder Gate',
      start: 11.5,
      end: 16.5,
      caption: '#buy-feeder unlocks at 45c: 0.08 -> 0.16 golden rate',
      narration: 'Thirty coins bounce off the forty-five coin feeder gate. At forty-five, it unlocks and doubles golden egg odds.'
    }
  ];

  const weathers = [
    { name: 'Sunny', mod: 'baseline', badgeFill: '#78350F', badgeStroke: '#FBBF24', skyTop: '#0F172A', skyBot: '#1E293B', ground: '#14532D' },
    { name: 'Breezy', mod: '+15% market', badgeFill: '#0C4A6E', badgeStroke: '#38BDF8', skyTop: '#0F172A', skyBot: '#164E63', ground: '#166534' },
    { name: 'Rainy', mod: '45% forage', badgeFill: '#1E3A8A', badgeStroke: '#60A5FA', skyTop: '#0B1324', skyBot: '#1E293B', ground: '#064E3B' },
    { name: 'Cold Snap', mod: 'chill', badgeFill: '#1E293B', badgeStroke: '#BAE6FD', skyTop: '#0F172A', skyBot: '#1E3A5F', ground: '#334155' }
  ];

  function drawPill(ctx, x, y, w, h, text, opts) {
    const o = opts || {};
    ctx.save();
    ctx.fillStyle = o.fill || '#0F172A';
    ctx.strokeStyle = o.stroke || '#475569';
    ctx.lineWidth = o.lw || 1.5;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, o.r || 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = o.fg || '#F8FAFC';
    ctx.font = o.font || '600 10px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, x + w / 2, y + h / 2 + 0.5);
    ctx.restore();
  }

  function drawHen(ctx, x, y, plumage, wingColor, bob, facing, scale) {
    const s = scale || 1;
    ctx.save();
    ctx.translate(x, y + bob);
    ctx.scale(facing * s, s);
    ctx.strokeStyle = '#F59E0B';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(-2, 5); ctx.lineTo(-2, 9);
    ctx.moveTo(2, 5); ctx.lineTo(2, 9);
    ctx.stroke();
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.ellipse(0, 0, 8.5, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = wingColor;
    ctx.beginPath();
    ctx.ellipse(-1.5, 0.5, 4.5, 2.8, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.arc(6, -5, 3.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#EF4444';
    ctx.beginPath();
    ctx.arc(5.5, -8.8, 1.7, 0, Math.PI * 2);
    ctx.arc(7.4, -8.3, 1.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#F59E0B';
    ctx.beginPath();
    ctx.moveTo(9, -5.5); ctx.lineTo(12.2, -4.4); ctx.lineTo(9, -3.3);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = '#0F172A';
    ctx.beginPath();
    ctx.arc(7, -5.4, 0.85, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawGoldenEgg(ctx, x, y, scale, glow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    if (glow > 0) {
      const g = ctx.createRadialGradient(0, 0, 1, 0, 0, 12);
      g.addColorStop(0, 'rgba(251, 191, 36, ' + (0.55 * glow) + ')');
      g.addColorStop(1, 'rgba(251, 191, 36, 0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, 0, 12, 0, Math.PI * 2);
      ctx.fill();
    }
    const eg = ctx.createLinearGradient(-4, -7, 4, 7);
    eg.addColorStop(0, '#FEF08A');
    eg.addColorStop(0.55, '#F59E0B');
    eg.addColorStop(1, '#B45309');
    ctx.fillStyle = eg;
    ctx.beginPath();
    ctx.moveTo(0, -6.8);
    ctx.bezierCurveTo(5, -5.8, 5.2, 3.4, 0, 6.5);
    ctx.bezierCurveTo(-5.2, 3.4, -5, -5.8, 0, -6.8);
    ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.65)';
    ctx.beginPath();
    ctx.ellipse(-1.6, -2.4, 1, 2, -0.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawWeatherFx(ctx, x, y, w, h, wIdx, liveT) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y, w, h);
    ctx.clip();
    if (wIdx === 0) {
      const sx = x + w - 26;
      const sy = y + 22;
      ctx.fillStyle = '#FBBF24';
      ctx.beginPath();
      ctx.arc(sx, sy, 8, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(253, 230, 138, 0.7)';
      ctx.lineWidth = 1.5;
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4 + liveT * 0.5;
        ctx.beginPath();
        ctx.moveTo(sx + Math.cos(a) * 10, sy + Math.sin(a) * 10);
        ctx.lineTo(sx + Math.cos(a) * 14, sy + Math.sin(a) * 14);
        ctx.stroke();
      }
    } else if (wIdx === 1) {
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.65)';
      ctx.lineWidth = 1.6;
      ctx.lineCap = 'round';
      for (let i = 0; i < 5; i++) {
        const rx = x + ((liveT * 95 + i * 88) % (w + 60)) - 40;
        const ry = y + 16 + (i % 3) * 18;
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.quadraticCurveTo(rx + 18, ry - 4, rx + 36, ry);
        ctx.stroke();
      }
    } else if (wIdx === 2) {
      ctx.strokeStyle = 'rgba(96, 165, 250, 0.7)';
      ctx.lineWidth = 1.3;
      for (let i = 0; i < 16; i++) {
        const rx = x + ((i * 29 + 13) % w);
        const ry = y + ((liveT * 110 + i * 23) % (h - 24));
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 3, ry + 8);
        ctx.stroke();
      }
    } else {
      ctx.fillStyle = 'rgba(224, 242, 254, 0.8)';
      for (let i = 0; i < 14; i++) {
        const sx = x + ((i * 33 + Math.sin(liveT * 2 + i) * 8) % w);
        const sy = y + ((liveT * 34 + i * 19) % (h - 20));
        ctx.beginPath();
        ctx.arc(sx, sy, 1.7, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.restore();
  }

  function drawVmCard(ctx, x, y, title, day, wIdx, gold, flock, synced, liveT, seedOffset) {
    const w = 186;
    const h = 148;
    const info = weathers[wIdx];
    ctx.save();
    ctx.fillStyle = '#0F172A';
    ctx.strokeStyle = synced ? '#10B981' : '#EF4444';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = '#1E293B';
    ctx.beginPath();
    ctx.roundRect(x + 1, y + 1, w - 2, 24, [7, 7, 0, 0]);
    ctx.fill();
    ctx.fillStyle = '#E2E8F0';
    ctx.font = '700 10px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(title, x + 10, y + 13);
    ctx.fillStyle = '#94A3B8';
    ctx.textAlign = 'right';
    ctx.fillText('day ' + day, x + w - 10, y + 13);

    const rows = [
      ['#weather', info.name, info.badgeStroke],
      ['#golden', String(gold) + ' (3x)', '#FBBF24'],
      ['flock', String(flock) + ' hens', '#A7F3D0']
    ];
    for (let i = 0; i < rows.length; i++) {
      const ry = y + 38 + i * 18;
      ctx.textAlign = 'left';
      ctx.fillStyle = '#94A3B8';
      ctx.font = '500 9.5px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText(rows[i][0], x + 10, ry);
      ctx.textAlign = 'right';
      ctx.fillStyle = rows[i][2];
      ctx.font = '700 9.5px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillText(rows[i][1], x + w - 10, ry);
    }

    const yx = x + 8;
    const yy = y + 90;
    const yw = w - 16;
    const yh = 50;
    ctx.fillStyle = info.skyBot;
    ctx.beginPath();
    ctx.roundRect(yx, yy, yw, yh, 5);
    ctx.fill();
    ctx.fillStyle = info.ground;
    ctx.fillRect(yx, yy + yh - 16, yw, 16);
    drawWeatherFx(ctx, yx, yy, yw, yh, wIdx, liveT);
    const b1 = Math.sin(liveT * 4.5 + (synced ? 0 : seedOffset)) * 1.1;
    const b2 = Math.sin(liveT * 4.1 + 1.2 + (synced ? 0 : seedOffset)) * 1.0;
    drawHen(ctx, yx + 48, yy + yh - 14, '#F59E0B', '#B45309', b1, 1, 0.82);
    drawHen(ctx, yx + 116, yy + yh - 13, '#D97706', '#78350F', b2, -1, 0.82);
    ctx.restore();
  }

  return engine.mount(container, {
    duration: 16.5,
    scrubberLabel: 'Henhouse PRNG & Flock Loop',
    beats,
    meta,
    render(ctx, { t, liveT }) {
      engine.drawBackdrop(ctx);

      if (t < 5.5) {
        const fade = 1 - engine.smoothstep(5.1, 5.5, t);
        ctx.save();
        ctx.globalAlpha = fade;
        const locked = t >= 2.0;
        const seedY = locked ? 42 : engine.lerp(36, 42, engine.smoothstep(1.4, 2.0, t));
        drawPill(ctx, 130, seedY, 220, 22, locked ? 'seed: "qa-seed-1"  |  next-day' : 'unseeded PRNG  |  next-day', {
          fill: locked ? '#064E3B' : '#450A0A',
          stroke: locked ? '#10B981' : '#EF4444',
          fg: locked ? '#ECFDF5' : '#FECACA'
        });

        const step = locked ? Math.min(3, Math.floor((t - 2.0) / 1.1) + 1) : 1;
        const wA = locked ? (step - 1) % 4 : 0;
        const wB = locked ? wA : 2;
        const goldA = locked ? Math.floor(step / 2) + 1 : 1;
        const goldB = locked ? goldA : 0;

        drawVmCard(ctx, 22, 74, 'node:vm #1', step, wA, goldA, 5, locked, liveT, 0.4);
        drawVmCard(ctx, 272, 74, 'node:vm #2', step, wB, goldB, locked ? 5 : 4, locked, liveT, 2.7);

        ctx.strokeStyle = locked ? '#10B981' : '#EF4444';
        ctx.lineWidth = 2;
        ctx.setLineDash(locked ? [] : [4, 3]);
        ctx.beginPath();
        ctx.moveTo(208, 148);
        ctx.lineTo(272, 148);
        ctx.stroke();
        ctx.setLineDash([]);

        drawPill(ctx, 212, 137, 56, 22, locked ? 'MATCH' : 'DRIFT', {
          fill: locked ? '#064E3B' : '#7F1D1D',
          stroke: locked ? '#10B981' : '#EF4444',
          fg: '#F8FAFC'
        });

        if (locked) {
          drawPill(ctx, 165, 225 - 2, 150, 18, 'verify.mjs: C068 PASS', {
            fill: '#0F172A',
            stroke: '#10B981',
            fg: '#A7F3D0',
            font: '600 9px ui-monospace, SFMono-Regular, Menlo, monospace'
          });
        }
        ctx.restore();
      } else if (t < 11.5) {
        const enter = engine.smoothstep(5.5, 5.9, t);
        const exit = 1 - engine.smoothstep(11.1, 11.5, t);
        ctx.save();
        ctx.globalAlpha = enter * exit;

        const localT = t - 5.5;
        const wIdx = Math.min(3, Math.floor(localT / 1.5));
        const info = weathers[wIdx];
        const goldCount = localT < 1.8 ? 0 : (localT < 4.0 ? 1 : 2);
        const coins = 24 + goldCount * 9;

        ctx.fillStyle = '#0F172A';
        ctx.strokeStyle = '#334155';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(22, 38, 436, 184, 10);
        ctx.fill();
        ctx.stroke();

        drawPill(ctx, 30, 45, 134, 22, '#weather: ' + info.name, {
          fill: info.badgeFill,
          stroke: info.badgeStroke,
          fg: '#F8FAFC'
        });
        drawPill(ctx, 172, 45, 106, 22, '#golden: ' + goldCount + ' (3x)', {
          fill: '#422006',
          stroke: '#FBBF24',
          fg: '#FEF08A'
        });
        drawPill(ctx, 286, 45, 76, 22, 'coins: ' + coins + 'c', {
          fill: '#1E293B',
          stroke: '#64748B',
          fg: '#E2E8F0'
        });
        drawPill(ctx, 370, 45, 80, 22, '#buy-feeder', {
          fill: '#1E293B',
          stroke: '#475569',
          fg: '#94A3B8'
        });

        const yx = 30;
        const yy = 74;
        const yw = 420;
        const yh = 140;
        const skyGrad = ctx.createLinearGradient(0, yy, 0, yy + yh);
        skyGrad.addColorStop(0, info.skyTop);
        skyGrad.addColorStop(1, info.skyBot);
        ctx.fillStyle = skyGrad;
        ctx.beginPath();
        ctx.roundRect(yx, yy, yw, yh, 7);
        ctx.fill();

        ctx.fillStyle = info.ground;
        ctx.beginPath();
        ctx.roundRect(yx, yy + yh - 36, yw, 36, [0, 0, 7, 7]);
        ctx.fill();

        drawWeatherFx(ctx, yx, yy, yw, yh, wIdx, liveT);

        ctx.fillStyle = '#451A03';
        ctx.fillRect(yx + 22, yy + yh - 66, 54, 32);
        ctx.fillStyle = '#78350F';
        ctx.beginPath();
        ctx.moveTo(yx + 16, yy + yh - 66);
        ctx.lineTo(yx + 49, yy + yh - 88);
        ctx.lineTo(yx + 82, yy + yh - 66);
        ctx.closePath();
        ctx.fill();

        drawHen(ctx, yx + 135, yy + yh - 34, '#F59E0B', '#B45309', Math.sin(liveT * 4.4) * 1.4, 1, 1.1);
        drawHen(ctx, yx + 225, yy + yh - 31, '#B45309', '#78350F', Math.sin(liveT * 3.9 + 1.1) * 1.2, -1, 1.05);
        drawHen(ctx, yx + 315, yy + yh - 35, '#FDE68A', '#D97706', Math.sin(liveT * 4.8 + 2.2) * 1.3, -1, 1.08);

        drawPill(ctx, yx + 12, yy + 10, 118, 20, info.mod, {
          fill: 'rgba(15, 23, 42, 0.85)',
          stroke: info.badgeStroke,
          fg: '#F8FAFC'
        });

        if (localT >= 1.4 && localT < 2.3) {
          const p = engine.easeSpring((localT - 1.4) / 0.9);
          drawGoldenEgg(ctx, engine.lerp(165, 225, p), engine.lerp(162, 70, p), 1.05, 0.9);
        } else if (localT >= 3.6 && localT < 4.5) {
          const p = engine.easeSpring((localT - 3.6) / 0.9);
          drawGoldenEgg(ctx, engine.lerp(255, 225, p), engine.lerp(165, 70, p), 1.05, 0.9);
        }
        drawGoldenEgg(ctx, yx + 382, yy + yh - 42, 0.95, 0.75);
        ctx.restore();
      } else {
        const enter = engine.smoothstep(11.5, 11.9, t);
        ctx.save();
        ctx.globalAlpha = enter;
        const localT = t - 11.5;
        const enough = localT >= 1.8;
        const bought = localT >= 2.6;
        const coins = bought ? 0 : (enough ? 45 : 30);
        const rejectShake = (!enough && localT > 0.7 && localT < 1.3) ? engine.boilOffset(liveT, 7, 3) : 0;

        ctx.fillStyle = '#0F172A';
        ctx.strokeStyle = '#334155';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(24 + rejectShake, 42, 204, 178, 9);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#94A3B8';
        ctx.font = '700 10px ui-monospace, SFMono-Regular, Menlo, monospace';
        ctx.textAlign = 'left';
        ctx.fillText('app.html · #buy-feeder', 36 + rejectShake, 60);

        drawPill(ctx, 36 + rejectShake, 74, 180, 26, 'coins: ' + coins + 'c  (need 45c)', {
          fill: '#1E293B',
          stroke: bought ? '#10B981' : (enough ? '#FBBF24' : '#EF4444'),
          fg: '#F8FAFC'
        });

        drawPill(ctx, 36 + rejectShake, 112, 180, 32, bought ? 'Auto-Feeder: ON' : (enough ? 'Buy Auto-Feeder (45c)' : 'Locked (< 45c)'), {
          fill: bought ? '#064E3B' : (enough ? '#065F46' : '#450A0A'),
          stroke: bought || enough ? '#10B981' : '#EF4444',
          fg: '#F8FAFC'
        });

        drawPill(ctx, 36 + rejectShake, 158, 180, 22, bought ? '45c deducted -> active' : (enough ? 'Ready to purchase' : 'Purchase rejected'), {
          fill: '#0F172A',
          stroke: bought ? '#10B981' : (enough ? '#FBBF24' : '#EF4444'),
          fg: bought ? '#A7F3D0' : (enough ? '#FEF08A' : '#FCA5A5'),
          font: '600 9.5px ui-monospace, SFMono-Regular, Menlo, monospace'
        });

        ctx.fillStyle = '#0F172A';
        ctx.strokeStyle = bought ? '#10B981' : '#334155';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(242, 42, 214, 178, 9);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#94A3B8';
        ctx.font = '700 10px ui-monospace, SFMono-Regular, Menlo, monospace';
        ctx.textAlign = 'left';
        ctx.fillText('game.js · Feeder Effect', 254, 60);

        const rateVal = bought ? '0.16 (2x)' : '0.08 (base)';
        drawPill(ctx, 254, 74, 190, 26, 'Golden Rate: ' + rateVal, {
          fill: bought ? '#422006' : '#1E293B',
          stroke: bought ? '#FBBF24' : '#475569',
          fg: bought ? '#FEF08A' : '#CBD5E1'
        });

        const barFill = bought ? 1 : 0.5;
        ctx.fillStyle = '#1E293B';
        ctx.beginPath();
        ctx.roundRect(254, 110, 190, 12, 6);
        ctx.fill();
        ctx.fillStyle = bought ? '#FBBF24' : '#64748B';
        ctx.beginPath();
        ctx.roundRect(254, 110, 190 * barFill, 12, 6);
        ctx.fill();

        drawPill(ctx, 254, 134, 190, 24, bought ? 'Starvation slowed + Cold mitigated' : 'Standard starvation & chill', {
          fill: bought ? '#064E3B' : '#1E293B',
          stroke: bought ? '#10B981' : '#475569',
          fg: bought ? '#A7F3D0' : '#94A3B8',
          font: '600 9px ui-monospace, SFMono-Regular, Menlo, monospace'
        });

        drawGoldenEgg(ctx, 304, 188, 1.0, bought ? 0.95 : 0.3);
        if (bought) {
          drawGoldenEgg(ctx, 330, 188, 1.0, 0.95);
          drawPill(ctx, 356, 177, 88, 22, 'C068 PASS', {
            fill: '#064E3B',
            stroke: '#10B981',
            fg: '#ECFDF5'
          });
        }
        ctx.restore();
      }

      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}
