export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: '1. Naive Unseeded Roll',
      start: 0,
      end: 4.5,
      but: 'Unseeded rolls drift every time you replay',
      so: 'A locked seed key drives the daily crank',
      term: 'Seeded PRNG · game.js',
      narration: 'An unseeded roll drifts on replay, so a locked seed key drives the daily crank identically.'
    },
    {
      label: '2. Weather & 3x Chute',
      start: 4.5,
      end: 9,
      but: 'Flat loops ignore weather and rare egg yields',
      so: 'Vane states route 3x gold eggs and forage',
      term: 'weatherForStep & Golden 3x',
      narration: 'Each crank turns the weather vane, routing Breezy market surges, Rainy worm forage, and triple-value golden eggs.'
    },
    {
      label: '3. 45-Coin Feeder Gate',
      start: 9,
      end: 13.5,
      but: 'Under-funded clicks (<45c) try to unlock feeder',
      so: '45c gate rejects 30c, unlocks 2x golden rate',
      term: 'Auto-Feeder Gate (45c)',
      narration: 'A thirty-coin token bounces off the Auto-Feeder gate, while forty-five coins unlock double golden egg drops.'
    },
    {
      label: '4. Twin-VM Replay Lock',
      start: 13.5,
      end: 18,
      but: 'Any hidden drift breaks saved farm replays',
      so: 'Twin VM runs match weather, gold & flock state',
      term: 'verify.mjs · C068 Lock',
      narration: 'Pulling back, two isolated VM runs replay the exact same weather, golden eggs, and flock state.'
    }
  ];

  const weatherStates = ['Sunny', 'Breezy +15%', 'Rainy Forage', 'Cold Snap'];

  return engine.mount(container, {
    duration: 18,
    scrubberLabel: 'Henhouse PRNG & Daily Loop',
    beats,
    meta,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);
      const rng = engine.createRNG(68);
      const boil = engine.boilOffset(t, 0.7);

      const zoomIn = engine.smoothstep(4.3, 5.4, t) * (1 - engine.smoothstep(13.2, 14.3, t));
      const zoom = engine.lerp(1, 1.52, zoomIn);
      const camX = engine.lerp(240, 240, zoomIn);
      const camY = engine.lerp(135, 132, zoomIn);

      engine.withCamera(ctx, { x: camX, y: camY, zoom }, () => {
        const inBeat1 = t < 4.5;
        const inBeat2 = t >= 4.5 && t < 9;
        const inBeat3 = t >= 9 && t < 13.5;
        const inBeat4 = t >= 13.5;

        const seedLocked = t >= 2.25;
        const feederUnlocked = t >= 11.4;

        // Dim outer twin capsules during middle zoom beats
        ctx.save();
        ctx.globalAlpha = (inBeat2 || inBeat3) ? 0.38 : 1;

        const leftPulse = engine.breathe(t, 0.5, 0.03);
        const rightPulse = seedLocked ? leftPulse : engine.breathe(t + 1.3, 0.8, 0.04);

        engine.drawCapsule(ctx, 44, 72 + boil.y * 0.3, 134, 114, {
          label: 'VM RUN A',
          stroke: seedLocked ? '#10B981' : '#F59E0B',
          fill: '#1E293B'
        });
        engine.drawCapsule(ctx, 302, 72 - boil.y * 0.3, 134, 114, {
          label: 'VM RUN B',
          stroke: seedLocked ? '#10B981' : '#EF4444',
          fill: '#1E293B'
        });

        // Seed sockets on twin capsules
        engine.drawSocket(ctx, 111, 116, 'star', {
          stroke: seedLocked ? '#10B981' : '#94A3B8',
          scale: 1 + leftPulse
        });
        engine.drawSocket(ctx, 369, 116, 'star', {
          stroke: seedLocked ? '#10B981' : '#EF4444',
          scale: 1 + rightPulse
        });

        // Seed key pieces clicking into place
        const keyDrop = engine.springMove(0, 1, engine.smoothstep(1.9, 2.7, t));
        engine.drawKeyPiece(ctx, 111, engine.lerp(56, 116, keyDrop), 'star', {
          fill: seedLocked ? '#FBBF24' : '#94A3B8',
          label: 'SEED'
        });
        engine.drawKeyPiece(ctx, 369, engine.lerp(56, 116, keyDrop), 'star', {
          fill: seedLocked ? '#FBBF24' : '#94A3B8',
          label: 'SEED'
        });

        // Weather & Egg readouts inside twin runs
        const driftIdxA = Math.floor((t * 1.4) % 4);
        const driftIdxB = seedLocked ? driftIdxA : Math.floor((t * 2.3 + 2) % 4);
        engine.drawBrassTag(ctx, 111, 158, seedLocked ? weatherStates[driftIdxA] : 'DRIFT: ' + weatherStates[driftIdxA], {
          fill: seedLocked ? '#0F172A' : '#451A03',
          stroke: seedLocked ? '#10B981' : '#F59E0B'
        });
        engine.drawBrassTag(ctx, 369, 158, seedLocked ? weatherStates[driftIdxB] : 'DRIFT: ' + weatherStates[driftIdxB], {
          fill: seedLocked ? '#0F172A' : '#450A0A',
          stroke: seedLocked ? '#10B981' : '#EF4444'
        });
        ctx.restore();

        // Central Henhouse Mechanism (active hero in Beats 2 & 3, bridged in Beat 4)
        ctx.save();
        ctx.globalAlpha = inBeat1 ? 0.38 : 1;

        engine.drawPipe(ctx, 178, 128, 202, 128, {
          stroke: seedLocked ? '#38BDF8' : '#64748B',
          flow: seedLocked ? (t * 2) % 1 : 0
        });
        engine.drawPipe(ctx, 278, 128, 302, 128, {
          stroke: seedLocked ? '#10B981' : '#64748B',
          flow: seedLocked ? (t * 2) % 1 : 0
        });

        engine.drawCapsule(ctx, 186, 68, 108, 124, {
          label: inBeat3 ? 'FEEDER GATE' : 'HENHOUSE',
          stroke: feederUnlocked ? '#10B981' : (inBeat2 ? '#F59E0B' : '#94A3B8'),
          fill: '#0F172A'
        });

        if (inBeat2) {
          const wStep = Math.floor(engine.stagger(t - 4.5, 0, 0.9) * 1.1) % 4;
          const activeWeather = weatherStates[Math.max(0, Math.min(3, wStep))];
          engine.drawBrassTag(ctx, 240, 104, activeWeather, {
            fill: '#1E293B',
            stroke: activeWeather === 'Cold Snap' ? '#38BDF8' : '#F59E0B'
          });
          const eggPhase = engine.springMove(0, 1, ((t - 4.5) * 0.9) % 1);
          engine.drawKeyPiece(ctx, 240, engine.lerp(122, 162, eggPhase), 'hex', {
            fill: '#FBBF24',
            label: '3x GOLD'
          });
          engine.drawBrassTag(ctx, 240, 174, 'GOLDEN_MULT=3', {
            fill: '#422006',
            stroke: '#FBBF24'
          });
        } else if (inBeat3) {
          engine.drawSocket(ctx, 240, 126, 'hex', {
            stroke: feederUnlocked ? '#10B981' : (t < 11 ? '#EF4444' : '#94A3B8')
          });
          // 30c rejection (9.0 -> 10.8)
          if (t < 11.0) {
            const try30 = engine.smoothstep(9.1, 10.0, t);
            const bounce = engine.smoothstep(10.0, 10.8, t);
            const x30 = engine.lerp(200, 232, try30) - bounce * 26;
            engine.drawKeyPiece(ctx, x30, 126, 'hex', {
              fill: '#EF4444',
              label: '30c'
            });
            if (t > 9.95 && t < 10.6) {
              engine.drawSparks(ctx, 236, 126, t - 9.95, { color: '#EF4444', rng });
            }
            engine.drawBrassTag(ctx, 240, 170, 'REJECT < 45c', {
              fill: '#450A0A',
              stroke: '#EF4444'
            });
          } else {
            // 45c acceptance (11.0 -> 13.5)
            const enter45 = engine.springMove(0, 1, engine.smoothstep(11.0, 11.6, t));
            engine.drawKeyPiece(ctx, engine.lerp(282, 240, enter45), 126, 'hex', {
              fill: '#10B981',
              label: '45c'
            });
            if (t >= 11.4 && t < 12.1) {
              engine.drawSparks(ctx, 240, 126, t - 11.4, { color: '#10B981', rng });
            }
            engine.drawBrassTag(ctx, 240, 170, '2x GOLD · 0.16', {
              fill: '#064E3B',
              stroke: '#10B981'
            });
          }
        } else {
          // Beat 1 dimmed preview or Beat 4 earned invariant
          engine.drawSocket(ctx, 240, 126, 'hex', {
            stroke: inBeat4 ? '#10B981' : '#64748B'
          });
          engine.drawBrassTag(ctx, 240, 166, inBeat4 ? 'C068 PASS' : 'DAILY LOOP', {
            fill: inBeat4 ? '#064E3B' : '#1E293B',
            stroke: inBeat4 ? '#10B981' : '#64748B'
          });
          if (inBeat4 && t < 14.6) {
            engine.drawSparks(ctx, 240, 126, t - 13.5, { color: '#10B981', rng });
          }
        }
        ctx.restore();
      });

      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}
