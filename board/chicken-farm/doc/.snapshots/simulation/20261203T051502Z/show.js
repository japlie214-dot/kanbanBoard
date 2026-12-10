export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: '1. Seeded Yard Crank',
      start: 0,
      end: 4.5,
      but: 'Unseeded rolls drift between replays',
      so: 'A locked seed key syncs both farmyards',
      term: 'Seeded PRNG · game.js',
      narration: 'Without a seed, two replays drift into different weather, so a locked seed key drives both henhouses in lockstep.'
    },
    {
      label: '2. Weather & 3x Gold',
      start: 4.5,
      end: 9,
      but: 'Flat loops ignore sky & rare egg value',
      so: 'Weather dial routes +15% & 3x gold eggs',
      term: 'weatherForStep & Golden 3x',
      narration: 'Each daily crank turns the sky dial through Sunny, Breezy, Rainy, and Cold Snap while dropping triple-value golden eggs.'
    },
    {
      label: '3. 45c Feeder Gate',
      start: 9,
      end: 13.5,
      but: 'Under-funded clicks (<45c) try to unlock',
      so: '45c gate rejects 30c, doubles gold rate',
      term: 'Auto-Feeder Gate (45c)',
      narration: 'A thirty-coin offer bounces off the locked Auto-Feeder hopper, while forty-five coins open it and double golden egg drops.'
    },
    {
      label: '4. Twin-VM Determinism',
      start: 13.5,
      end: 18,
      but: 'Any hidden drift breaks saved replays',
      so: 'Twin VM runs match weather, gold & flock',
      term: 'verify.mjs · C068 Lock',
      narration: 'Pulling back, two isolated VM runs replay the exact same weather, golden egg count, and flock survival state.'
    }
  ];

  const weatherList = [
    { name: 'Sunny', badge: 'Sunny · Base', color: '#FBBF24' },
    { name: 'Breezy', badge: 'Breezy +15%', color: '#38BDF8' },
    { name: 'Rainy', badge: 'Rainy Forage', color: '#60A5FA' },
    { name: 'Cold Snap', badge: 'Cold Snap', color: '#93C5FD' }
  ];

  function drawHen(ctx, x, y, plumage, bob, facing) {
    ctx.save();
    ctx.translate(x, y + bob);
    ctx.scale(facing, 1);
    // Body
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.ellipse(0, 0, 9, 6.5, 0, 0, Math.PI * 2);
    ctx.fill();
    // Wing
    ctx.fillStyle = 'rgba(0,0,0,0.18)';
    ctx.beginPath();
    ctx.ellipse(-1.5, 0.5, 5, 3, -0.2, 0, Math.PI * 2);
    ctx.fill();
    // Head
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.arc(6.5, -5.5, 4, 0, Math.PI * 2);
    ctx.fill();
    // Comb
    ctx.fillStyle = '#EF4444';
    ctx.beginPath();
    ctx.arc(6, -9.5, 2, 0, Math.PI * 2);
    ctx.arc(8, -9, 1.6, 0, Math.PI * 2);
    ctx.fill();
    // Beak
    ctx.fillStyle = '#F59E0B';
    ctx.beginPath();
    ctx.moveTo(10, -6);
    ctx.lineTo(13.5, -4.8);
    ctx.lineTo(10, -3.5);
    ctx.closePath();
    ctx.fill();
    // Eye
    ctx.fillStyle = '#0F172A';
    ctx.beginPath();
    ctx.arc(7.6, -6, 0.9, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawWeatherIcon(ctx, cx, cy, kind, t) {
    ctx.save();
    ctx.translate(cx, cy);
    if (kind === 0) {
      // Sunny
      ctx.fillStyle = '#FBBF24';
      ctx.beginPath();
      ctx.arc(0, 0, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#FDE68A';
      ctx.lineWidth = 1.6;
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4 + t * 0.7;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 9.5, Math.sin(a) * 9.5);
        ctx.lineTo(Math.cos(a) * 12.5, Math.sin(a) * 12.5);
        ctx.stroke();
      }
    } else if (kind === 1) {
      // Breezy
      ctx.strokeStyle = '#38BDF8';
      ctx.lineWidth = 2;
      ctx.lineCap = 'round';
      const shift = Math.sin(t * 4) * 2;
      ctx.beginPath();
      ctx.moveTo(-11 + shift, -4);
      ctx.bezierCurveTo(-3, -7, 3, -1, 10, -4);
      ctx.moveTo(-9 + shift, 2);
      ctx.bezierCurveTo(-1, -1, 5, 5, 11, 2);
      ctx.stroke();
    } else if (kind === 2) {
      // Rainy cloud
      ctx.fillStyle = '#94A3B8';
      ctx.beginPath();
      ctx.arc(-5, -2, 5.5, 0, Math.PI * 2);
      ctx.arc(3, -3, 6.5, 0, Math.PI * 2);
      ctx.arc(8, 0, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#60A5FA';
      ctx.lineWidth = 1.6;
      for (let i = -1; i <= 1; i++) {
        const drop = ((t * 18 + (i + 1) * 4) % 8);
        ctx.beginPath();
        ctx.moveTo(i * 5, 4 + drop * 0.5);
        ctx.lineTo(i * 5 - 1.5, 8 + drop * 0.5);
        ctx.stroke();
      }
    } else {
      // Cold Snap
      ctx.strokeStyle = '#BAE6FD';
      ctx.lineWidth = 1.8;
      for (let i = 0; i < 3; i++) {
        const a = (i * Math.PI) / 3 + t * 0.3;
        ctx.beginPath();
        ctx.moveTo(-Math.cos(a) * 10, -Math.sin(a) * 10);
        ctx.lineTo(Math.cos(a) * 10, Math.sin(a) * 10);
        ctx.stroke();
      }
      ctx.fillStyle = '#E0F2FE';
      ctx.beginPath();
      ctx.arc(0, 0, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawGoldenEgg(ctx, x, y, scale, glow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    if (glow > 0) {
      const g = ctx.createRadialGradient(0, 0, 2, 0, 0, 14);
      g.addColorStop(0, 'rgba(251, 191, 36, ' + (0.55 * glow) + ')');
      g.addColorStop(1, 'rgba(251, 191, 36, 0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, 0, 14, 0, Math.PI * 2);
      ctx.fill();
    }
    const eg = ctx.createLinearGradient(-5, -8, 5, 8);
    eg.addColorStop(0, '#FEF08A');
    eg.addColorStop(0.55, '#F59E0B');
    eg.addColorStop(1, '#B45309');
    ctx.fillStyle = eg;
    ctx.beginPath();
    ctx.moveTo(0, -8);
    ctx.bezierCurveTo(6, -7, 6.5, 4, 0, 7.5);
    ctx.bezierCurveTo(-6.5, 4, -6, -7, 0, -8);
    ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.65)';
    ctx.beginPath();
    ctx.ellipse(-2, -3, 1.3, 2.6, -0.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawMiniYard(ctx, cx, cy, label, weatherIdx, synced, henPlumage, t, seedOffset) {
    const x = cx - 54;
    const y = cy - 48;
    const w = 108;
    const h = 96;
    const boil = engine.boilOffset(t, seedOffset, 0.7);

    ctx.save();
    ctx.translate(0, boil * 0.25);
    // Card backdrop
    ctx.fillStyle = '#0F172A';
    ctx.strokeStyle = synced ? '#10B981' : '#EF4444';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 10);
    ctx.fill();
    ctx.stroke();

    // Grass strip
    ctx.fillStyle = weatherIdx === 3 ? '#1E3A5F' : '#14532D';
    ctx.beginPath();
    ctx.roundRect(x + 6, y + 60, w - 12, 24, [0, 0, 6, 6]);
    ctx.fill();

    // Little wooden coop
    ctx.fillStyle = '#92400E';
    ctx.fillRect(x + 14, y + 42, 30, 22);
    ctx.fillStyle = '#B91C1C';
    ctx.beginPath();
    ctx.moveTo(x + 10, y + 43);
    ctx.lineTo(x + 29, y + 29);
    ctx.lineTo(x + 48, y + 43);
    ctx.closePath();
    ctx.fill();
    // Coop door
    ctx.fillStyle = '#451A03';
    ctx.beginPath();
    ctx.roundRect(x + 24, y + 51, 10, 13, [4, 4, 0, 0]);
    ctx.fill();

    // Weather icon top-right of yard
    drawWeatherIcon(ctx, x + 80, y + 34, weatherIdx, t);

    // Hen in yard
    const henBob = Math.sin(t * 5 + (synced ? 0 : seedOffset)) * 1.4;
    drawHen(ctx, x + 70, y + 66, henPlumage, henBob, -1);

    // Label & weather readout
    engine.drawBadge(ctx, cx, y + 11, label, {
      fill: synced ? '#064E3B' : '#450A0A',
      stroke: synced ? '#10B981' : '#EF4444',
      fg: '#F8FAFC'
    });
    engine.drawBadge(ctx, cx, y + 89, weatherList[weatherIdx].name, {
      fill: '#1E293B',
      stroke: weatherList[weatherIdx].color,
      fg: '#F8FAFC'
    });
    ctx.restore();
  }

  return engine.mount(container, {
    duration: 18,
    scrubberLabel: 'Henhouse PRNG & Daily Loop',
    beats,
    meta,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);

      const zoomIn = engine.smoothstep(4.3, 5.2, t) * (1 - engine.smoothstep(13.2, 14.2, t));
      const zoom = engine.lerp(1, 1.22, zoomIn);
      const camX = 240;
      const camY = engine.lerp(132, 128, zoomIn);

      engine.withCamera(ctx, { x: camX, y: camY, zoom }, () => {
        const inBeat1 = t < 4.5;
        const inBeat2 = t >= 4.5 && t < 9;
        const inBeat3 = t >= 9 && t < 13.5;
        const inBeat4 = t >= 13.5;
        const seedLocked = t >= 2.1;
        const feederUnlocked = t >= 11.45;

        const wIdxA = Math.floor(t * 0.85) % 4;
        const wIdxB = seedLocked ? wIdxA : (Math.floor(t * 1.35) + 2) % 4;

        // Outer Twin Farmyards (hero in Beats 1 & 4, softly dimmed in Beats 2 & 3)
        ctx.save();
        ctx.globalAlpha = (inBeat2 || inBeat3) ? 0.32 : 1;
        drawMiniYard(ctx, 96, 132, 'VM RUN A', wIdxA, seedLocked, '#F59E0B', t, 1.1);
        drawMiniYard(ctx, 384, 132, 'VM RUN B', wIdxB, seedLocked, '#D97706', t, 2.7);
        ctx.restore();

        // Sync arrows between center clockwork and twin yards
        if (seedLocked) {
          const pulse = (t * 1.6) % 1;
          engine.drawCurvedArrow(ctx, 182, 128, 152, 128, {
            color: '#10B981',
            curve: -10,
            pulse,
            alpha: (inBeat2 || inBeat3) ? 0.35 : 0.95
          });
          engine.drawCurvedArrow(ctx, 298, 128, 328, 128, {
            color: '#10B981',
            curve: 10,
            pulse,
            alpha: (inBeat2 || inBeat3) ? 0.35 : 0.95
          });
        }

        // Central Henhouse Mechanism
        ctx.save();
        const centerX = 240;
        const centerY = 128;

        // Main wooden & brass housing
        ctx.fillStyle = '#1E293B';
        ctx.strokeStyle = feederUnlocked ? '#10B981' : (seedLocked ? '#F59E0B' : '#64748B');
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.roundRect(178, 62, 124, 138, 12);
        ctx.fill();
        ctx.stroke();

        if (inBeat1) {
          // Beat 1: Brass Seed Crank & Key
          const dialAngle = seedLocked ? t * 2.4 : t * 0.7;
          engine.drawDial(ctx, centerX, 118, 26, dialAngle, {
            stroke: seedLocked ? '#10B981' : '#F59E0B',
            needle: '#FDE68A'
          });
          const keyY = engine.springMove(t, 1.85, 50, 118, 'snappy');
          ctx.save();
          ctx.translate(centerX, keyY);
          ctx.fillStyle = seedLocked ? '#FBBF24' : '#94A3B8';
          ctx.beginPath();
          ctx.arc(0, -6, 7, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillRect(-2.5, 0, 5, 14);
          ctx.fillRect(2.5, 6, 5, 3);
          ctx.restore();

          if (t >= 2.05 && t < 2.85) {
            engine.drawSparks(ctx, centerX, 118, (t - 2.05) / 0.8, '#FBBF24', 68);
          }
          engine.drawBadge(ctx, centerX, 178, seedLocked ? 'SEED LOCKED' : 'NO SEED DRIFT', {
            fill: seedLocked ? '#064E3B' : '#451A03',
            stroke: seedLocked ? '#10B981' : '#F59E0B',
            fg: '#F8FAFC'
          });
        } else if (inBeat2) {
          // Beat 2: Weather Sky Dial & 3x Golden Egg Chute
          const wStep = Math.min(3, Math.floor((t - 4.5) / 1.1));
          const wInfo = weatherList[wStep];
          engine.drawDial(ctx, centerX - 24, 102, 22, (wStep * Math.PI) / 2 - Math.PI / 2, {
            stroke: wInfo.color,
            needle: '#F8FAFC'
          });
          drawWeatherIcon(ctx, centerX + 26, 102, wStep, t);
          engine.drawBadge(ctx, centerX, 64, wInfo.badge, {
            fill: '#0F172A',
            stroke: wInfo.color,
            fg: '#F8FAFC'
          });

          // Golden Egg Chute & 3x Drop
          ctx.strokeStyle = '#64748B';
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(centerX - 26, 134);
          ctx.lineTo(centerX + 26, 134);
          ctx.stroke();

          const dropProg = ((t - 4.5) * 0.9) % 1;
          const eggY = engine.lerp(136, 166, engine.easeSpring(dropProg));
          drawGoldenEgg(ctx, centerX, eggY, 1.15, 0.9);

          engine.drawBadge(ctx, centerX, 186, 'GOLDEN EGG = 3x', {
            fill: '#422006',
            stroke: '#FBBF24',
            fg: '#FEF08A'
          });
        } else if (inBeat3) {
          // Beat 3: 45-Coin Auto-Feeder Hopper & Padlock
          ctx.fillStyle = '#334155';
          ctx.beginPath();
          ctx.moveTo(centerX - 30, 82);
          ctx.lineTo(centerX + 30, 82);
          ctx.lineTo(centerX + 14, 126);
          ctx.lineTo(centerX - 14, 126);
          ctx.closePath();
          ctx.fill();
          ctx.strokeStyle = feederUnlocked ? '#10B981' : '#94A3B8';
          ctx.lineWidth = 1.8;
          ctx.stroke();

          engine.drawPadlock(ctx, centerX, 114, !feederUnlocked, { scale: 1.05 });

          if (t < 11.0) {
            const approach = engine.smoothstep(9.1, 9.9, t);
            const bounce = engine.smoothstep(9.9, 10.7, t);
            const coinX = engine.lerp(186, centerX - 14, approach) - bounce * 26;
            engine.drawCoin(ctx, coinX, 146, 12, {
              fill: '#EF4444',
              stroke: '#FCA5A5',
              label: '30c'
            });
            if (t >= 9.85 && t < 10.55) {
              engine.drawSparks(ctx, centerX - 10, 134, (t - 9.85) / 0.7, '#EF4444', 30);
            }
            engine.drawBadge(ctx, centerX, 184, 'REJECT < 45c', {
              fill: '#450A0A',
              stroke: '#EF4444',
              fg: '#FECACA'
            });
          } else {
            const coinX = engine.springMove(t, 11.0, 294, centerX, 'snappy');
            engine.drawCoin(ctx, coinX, 142, 12, {
              fill: '#10B981',
              stroke: '#6EE7B7',
              label: '45c'
            });
            if (t >= 11.45 && t < 12.25) {
              engine.drawSparks(ctx, centerX, 114, (t - 11.45) / 0.8, '#10B981', 45);
            }
            drawGoldenEgg(ctx, centerX - 18, 162, 0.9, 0.85);
            drawGoldenEgg(ctx, centerX + 18, 162, 0.9, 0.85);
            engine.drawBadge(ctx, centerX, 186, '2x GOLD · 0.16', {
              fill: '#064E3B',
              stroke: '#10B981',
              fg: '#A7F3D0'
            });
          }
        } else {
          // Beat 4: Verified Determinism Lock
          engine.drawDial(ctx, centerX, 104, 22, t * 2.2, {
            stroke: '#10B981',
            needle: '#A7F3D0'
          });
          drawGoldenEgg(ctx, centerX - 20, 148, 0.95, 0.9);
          drawGoldenEgg(ctx, centerX + 20, 148, 0.95, 0.9);
          if (t < 14.5) {
            engine.drawSparks(ctx, centerX, 124, (t - 13.5), '#10B981', 100);
          }
          engine.drawBadge(ctx, centerX, 184, 'C068 PASS', {
            fill: '#064E3B',
            stroke: '#10B981',
            fg: '#ECFDF5'
          });
        }
        ctx.restore();
      });

      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}
