export function mountShow(container, engine, meta) {
  const beats = [
    {
      label: '1. Seeded Camshaft',
      start: 0,
      end: 4.5,
      but: 'Unpinned drive gear slips, desyncing twin coops',
      so: 'Brass seed pin locks both gears in phase',
      term: 'Seeded PRNG · game.js',
      narration: 'Unpinned gears drift apart; one brass seed pin locks both.'
    },
    {
      label: '2. Sky Dial & 3x Gold',
      start: 4.5,
      end: 9,
      but: 'Flat loop ignores weather and rare egg value',
      so: 'Sky dial routes weather and 3x golden eggs',
      term: 'weatherForStep & 3x Gold',
      narration: 'The sky dial shifts daily weather while routing triple-value golden eggs.'
    },
    {
      label: '3. 45c Feeder Scale',
      start: 9,
      end: 13.5,
      but: '30c coin fails to tip the 45c feeder beam',
      so: '45c tips the scale, doubling golden drops',
      term: 'Auto-Feeder Gate (45c)',
      narration: 'Thirty coins bounce off the beam; forty-five tip it and double.'
    },
    {
      label: '4. Twin-Coop Replay',
      start: 13.5,
      end: 18,
      but: 'Any hidden drift breaks saved coop replays',
      so: 'Twin coops match weather, gold, and flock',
      term: 'verify.mjs · C068 Lock',
      narration: 'Pulled back, both coops replay identical weather, gold, and survival.'
    }
  ];

  const weatherList = [
    { tag: '#sunny', color: '#FBBF24' },
    { tag: '+15%', color: '#38BDF8' },
    { tag: 'forage', color: '#60A5FA' },
    { tag: 'chill', color: '#93C5FD' }
  ];

  function drawHen(ctx, x, y, plumage, bob, facing) {
    ctx.save();
    ctx.translate(x, y + bob);
    ctx.scale(facing, 1);
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.ellipse(0, 0, 8.5, 6, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = 'rgba(0,0,0,0.2)';
    ctx.beginPath();
    ctx.ellipse(-1.5, 0.5, 4.5, 2.8, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = plumage;
    ctx.beginPath();
    ctx.arc(6, -5, 3.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#EF4444';
    ctx.beginPath();
    ctx.arc(5.5, -8.8, 1.8, 0, Math.PI * 2);
    ctx.arc(7.5, -8.3, 1.4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#F59E0B';
    ctx.beginPath();
    ctx.moveTo(9.2, -5.5);
    ctx.lineTo(12.5, -4.4);
    ctx.lineTo(9.2, -3.2);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = '#0F172A';
    ctx.beginPath();
    ctx.arc(7, -5.5, 0.85, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawWeatherGlyph(ctx, cx, cy, kind, liveT) {
    ctx.save();
    ctx.translate(cx, cy);
    if (kind === 0) {
      ctx.fillStyle = '#FBBF24';
      ctx.beginPath();
      ctx.arc(0, 0, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#FDE68A';
      ctx.lineWidth = 1.5;
      for (let i = 0; i < 8; i++) {
        const a = (i * Math.PI) / 4 + liveT * 0.8;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 8, Math.sin(a) * 8);
        ctx.lineTo(Math.cos(a) * 11, Math.sin(a) * 11);
        ctx.stroke();
      }
    } else if (kind === 1) {
      ctx.strokeStyle = '#38BDF8';
      ctx.lineWidth = 1.8;
      ctx.lineCap = 'round';
      const shift = Math.sin(liveT * 4) * 2;
      ctx.beginPath();
      ctx.moveTo(-10 + shift, -3);
      ctx.bezierCurveTo(-3, -6, 3, 0, 9, -3);
      ctx.moveTo(-8 + shift, 3);
      ctx.bezierCurveTo(-1, 0, 5, 6, 10, 3);
      ctx.stroke();
    } else if (kind === 2) {
      ctx.fillStyle = '#94A3B8';
      ctx.beginPath();
      ctx.arc(-4.5, -2, 4.8, 0, Math.PI * 2);
      ctx.arc(2.5, -3, 5.6, 0, Math.PI * 2);
      ctx.arc(7, 0, 3.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#60A5FA';
      ctx.lineWidth = 1.5;
      for (let i = -1; i <= 1; i++) {
        const drop = (liveT * 18 + (i + 1) * 4) % 8;
        ctx.beginPath();
        ctx.moveTo(i * 4.5, 3 + drop * 0.5);
        ctx.lineTo(i * 4.5 - 1.2, 7 + drop * 0.5);
        ctx.stroke();
      }
    } else {
      ctx.strokeStyle = '#BAE6FD';
      ctx.lineWidth = 1.6;
      for (let i = 0; i < 3; i++) {
        const a = (i * Math.PI) / 3 + liveT * 0.4;
        ctx.beginPath();
        ctx.moveTo(-Math.cos(a) * 8.5, -Math.sin(a) * 8.5);
        ctx.lineTo(Math.cos(a) * 8.5, Math.sin(a) * 8.5);
        ctx.stroke();
      }
      ctx.fillStyle = '#E0F2FE';
      ctx.beginPath();
      ctx.arc(0, 0, 2.2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawGoldenEgg(ctx, x, y, scale, glow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    if (glow > 0) {
      const g = ctx.createRadialGradient(0, 0, 2, 0, 0, 13);
      g.addColorStop(0, 'rgba(251, 191, 36, ' + (0.5 * glow) + ')');
      g.addColorStop(1, 'rgba(251, 191, 36, 0)');
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(0, 0, 13, 0, Math.PI * 2);
      ctx.fill();
    }
    const eg = ctx.createLinearGradient(-4, -7, 4, 7);
    eg.addColorStop(0, '#FEF08A');
    eg.addColorStop(0.55, '#F59E0B');
    eg.addColorStop(1, '#B45309');
    ctx.fillStyle = eg;
    ctx.beginPath();
    ctx.moveTo(0, -7);
    ctx.bezierCurveTo(5.2, -6, 5.5, 3.5, 0, 6.8);
    ctx.bezierCurveTo(-5.5, 3.5, -5.2, -6, 0, -7);
    ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.65)';
    ctx.beginPath();
    ctx.ellipse(-1.8, -2.5, 1.1, 2.2, -0.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawCutawayCoop(ctx, cx, cy, weatherIdx, synced, henA, henB, liveT, seedOffset, goldCount) {
    const x = cx - 48;
    const y = cy - 42;
    const w = 96;
    const h = 84;
    const boil = engine.boilOffset(liveT, seedOffset, 0.5);

    ctx.save();
    ctx.translate(0, boil * 0.2);

    // Timber cutaway roof & walls
    ctx.fillStyle = '#1E1B18';
    ctx.strokeStyle = synced ? '#10B981' : '#EF4444';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x - 6, y + 22);
    ctx.lineTo(cx, y - 8);
    ctx.lineTo(x + w + 6, y + 22);
    ctx.lineTo(x + w, y + 22);
    ctx.lineTo(x + w, y + h);
    ctx.lineTo(x, y + h);
    ctx.lineTo(x, y + 22);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Sky window inside gable
    ctx.fillStyle = weatherIdx === 3 ? '#1E3A5F' : '#0F172A';
    ctx.beginPath();
    ctx.roundRect(x + 8, y + 24, w - 16, 30, 5);
    ctx.fill();
    drawWeatherGlyph(ctx, cx + 22, y + 39, weatherIdx, liveT);

    // Straw floor & perch
    ctx.fillStyle = weatherIdx === 3 ? '#1E293B' : '#78350F';
    ctx.fillRect(x + 8, y + 58, w - 16, 18);
    ctx.fillStyle = '#451A03';
    ctx.fillRect(x + 12, y + 56, w - 24, 3);

    // Varied breed hens
    const bob1 = Math.sin(liveT * 5 + (synced ? 0 : seedOffset)) * 1.3;
    const bob2 = Math.sin(liveT * 4.3 + 1.4 + (synced ? 0 : seedOffset)) * 1.1;
    drawHen(ctx, cx - 18, y + 60, henA, bob1, 1);
    drawHen(ctx, cx + 16, y + 62, henB, bob2, -1);

    // Golden egg basket in corner
    for (let i = 0; i < goldCount; i++) {
      drawGoldenEgg(ctx, x + 20 + i * 11, y + 46, 0.72, 0.75);
    }

    engine.drawBadge(ctx, cx, y + h + 11, weatherList[weatherIdx].tag, {
      fill: '#0F172A',
      stroke: weatherList[weatherIdx].color,
      fg: '#F8FAFC'
    });
    ctx.restore();
  }

  return engine.mount(container, {
    duration: 18,
    scrubberLabel: 'Henhouse Cutaway Machine',
    beats,
    meta,
    render(ctx, { t, liveT }) {
      engine.drawBackdrop(ctx);

      const zoomIn = engine.smoothstep(4.3, 5.2, t) * (1 - engine.smoothstep(13.2, 14.2, t));
      const zoom = engine.lerp(1, 1.2, zoomIn);
      const camY = engine.lerp(132, 136, zoomIn);

      engine.withCamera(ctx, { x: 240, y: camY, zoom }, () => {
        const inBeat1 = t < 4.5;
        const inBeat2 = t >= 4.5 && t < 9;
        const inBeat3 = t >= 9 && t < 13.5;
        const seedLocked = t >= 2.1;
        const feederUnlocked = t >= 11.45;

        const wIdxA = Math.floor(t * 0.85) % 4;
        const wIdxB = seedLocked ? wIdxA : (Math.floor(t * 1.45) + 2) % 4;
        const pulse = (liveT * 1.35) % 1;

        // Outer Cutaway Coops
        ctx.save();
        ctx.globalAlpha = (inBeat2 || inBeat3) ? 0.38 : 1;
        drawCutawayCoop(ctx, 92, 144, wIdxA, seedLocked, '#F59E0B', '#D97706', liveT, 1.1, feederUnlocked ? 2 : 1);
        drawCutawayCoop(ctx, 388, 144, wIdxB, seedLocked, '#B45309', '#FBBF24', liveT, 2.9, feederUnlocked ? 2 : 1);
        ctx.restore();

        // Drive Channels from Central Camshaft to Twin Coops
        engine.drawChannel(ctx, [[188, 108], [146, 126]], {
          width: 6,
          pulse,
          flowColor: seedLocked ? '#10B981' : '#64748B',
          dropColor: seedLocked ? '#A7F3D0' : '#EF4444',
          drops: 2
        });
        engine.drawChannel(ctx, [[292, 108], [334, 126]], {
          width: 6,
          pulse: seedLocked ? pulse : (liveT * 2.1 + 0.4) % 1,
          flowColor: seedLocked ? '#10B981' : '#EF4444',
          dropColor: seedLocked ? '#A7F3D0' : '#FCA5A5',
          drops: 2
        });

        // Central Cutaway Machine Frame
        ctx.save();
        ctx.fillStyle = '#0F172A';
        ctx.strokeStyle = feederUnlocked ? '#10B981' : (seedLocked ? '#F59E0B' : '#475569');
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.roundRect(166, 48, 148, 170, 12);
        ctx.fill();
        ctx.stroke();

        // Top Gear Train: Meshing Camshaft Gears (always alive via liveT)
        const mainAngle = liveT * 1.8;
        const leftAngle = -mainAngle * 1.4;
        const rightAngle = seedLocked ? -mainAngle * 1.4 : -liveT * 2.9 + 0.8;

        engine.drawGear(ctx, 198, 96, 17, leftAngle, {
          teeth: 8,
          fill: '#334155',
          stroke: seedLocked ? '#10B981' : '#94A3B8',
          pinned: seedLocked,
          pinColor: '#FBBF24'
        });
        engine.drawGear(ctx, 282, 96, 17, rightAngle, {
          teeth: 8,
          fill: '#334155',
          stroke: seedLocked ? '#10B981' : '#EF4444',
          pinned: seedLocked,
          pinColor: '#FBBF24'
        });
        engine.drawGear(ctx, 240, 86, 22, mainAngle, {
          teeth: 10,
          fill: '#1E293B',
          stroke: seedLocked ? '#FBBF24' : '#94A3B8',
          pinned: seedLocked,
          pinColor: '#FBBF24'
        });

        // Beat 1: Coupling Seed Pin Drop
        if (inBeat1) {
          const pinY = engine.springMove(t, 1.75, 42, 86, 'snappy');
          ctx.save();
          ctx.translate(240, pinY);
          ctx.fillStyle = seedLocked ? '#FBBF24' : '#CBD5E1';
          ctx.beginPath();
          ctx.arc(0, -4, 4.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillRect(-2, 0, 4, 9);
          ctx.restore();
          if (t >= 2.05 && t < 2.85) {
            engine.drawSparks(ctx, 240, 86, (t - 2.05) / 0.8, '#FBBF24', 68);
          }
        }

        // Beat 2: Sky Dial & 3x Golden Egg Chute
        if (inBeat2) {
          const wStep = Math.min(3, Math.floor((t - 4.5) / 1.1));
          const wInfo = weatherList[wStep];
          engine.drawDial(ctx, 212, 136, 18, (wStep * Math.PI) / 2 - Math.PI / 2, {
            stroke: wInfo.color,
            needle: '#F8FAFC'
          });
          drawWeatherGlyph(ctx, 266, 134, wStep, liveT);
          engine.drawBadge(ctx, 240, 56, '#weather ' + wInfo.tag, {
            fill: '#1E293B',
            stroke: wInfo.color,
            fg: '#F8FAFC'
          });

          const dropProg = ((t - 4.5) * 0.95) % 1;
          const eggY = engine.lerp(154, 192, engine.easeSpring(dropProg));
          drawGoldenEgg(ctx, 240, eggY, 1.1, 0.9);
          engine.drawBadge(ctx, 240, 208, '3x GOLD', {
            fill: '#422006',
            stroke: '#FBBF24',
            fg: '#FEF08A'
          });
        } else {
          // Lower Section: 45c Scale Beam & Cutaway Grain Tank
          const tankFill = feederUnlocked ? 0.82 : 0.28;
          engine.drawTank(ctx, 216, 174, 48, 30, tankFill, {
            liquidColor: feederUnlocked ? '#F59E0B' : '#64748B',
            waveT: liveT,
            stroke: feederUnlocked ? '#10B981' : '#94A3B8'
          });
          engine.drawPadlock(ctx, 240, 152, !feederUnlocked, { scale: 0.9 });

          let tilt = 0.22;
          if (inBeat3) {
            if (t < 11.1) {
              const approach = engine.smoothstep(9.1, 9.85, t);
              const bounce = engine.smoothstep(9.85, 10.65, t);
              const coinX = engine.lerp(182, 206, approach) - bounce * 22;
              const coinY = engine.lerp(122, 134, approach) + bounce * 18;
              tilt = 0.22 - engine.smoothstep(9.75, 9.95, t) * 0.08 + bounce * 0.08;
              engine.drawCoin(ctx, coinX, coinY, 10, {
                fill: '#EF4444',
                stroke: '#FCA5A5',
                label: '30c'
              });
              if (t >= 9.8 && t < 10.5) {
                engine.drawSparks(ctx, 208, 134, (t - 9.8) / 0.7, '#EF4444', 30);
              }
            } else {
              const drop = engine.easeSpring(engine.clamp((t - 11.1) / 0.6, 0, 1));
              const coinY = engine.lerp(110, 132, drop);
              tilt = engine.lerp(0.22, -0.26, drop);
              engine.drawCoin(ctx, 206, coinY, 10, {
                fill: '#10B981',
                stroke: '#6EE7B7',
                label: '45c'
              });
              if (t >= 11.45 && t < 12.25) {
                engine.drawSparks(ctx, 240, 152, (t - 11.45) / 0.8, '#10B981', 45);
              }
              engine.drawBadge(ctx, 240, 210, '2x 0.16', {
                fill: '#064E3B',
                stroke: '#10B981',
                fg: '#A7F3D0'
              });
            }
          } else if (feederUnlocked) {
            tilt = -0.26;
            engine.drawBadge(ctx, 240, 210, 'C068 PASS', {
              fill: '#064E3B',
              stroke: '#10B981',
              fg: '#ECFDF5'
            });
          }

          engine.drawScaleBeam(ctx, 240, 134, 34, tilt, {
            stroke: feederUnlocked ? '#10B981' : '#CBD5E1',
            beamColor: '#F59E0B'
          });
        }

        ctx.restore();
      });

      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}
