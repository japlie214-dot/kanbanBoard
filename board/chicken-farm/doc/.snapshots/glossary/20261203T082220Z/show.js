export function mountShow(container, engine, meta) {
  const DURATION = 17.0;
  const beats = [
    { label: 'Mismatched Rush', start: 0, end: 2.3, caption: 'Same farm, three different words', narration: 'Morning rush! Three helpers use three different names, and the whole market order jams.' },
    { label: 'Loose Note Fails', start: 2.3, end: 4.6, caption: 'Guessing breaks prices and counts', narration: 'A loose sticky note won\'t hold—one guesses ten percent, another forgets the golden basket.' },
    { label: 'One Rulebook', start: 4.6, end: 7.1, caption: 'One canonical glossary locks every rule', narration: 'So the farm locks one shared glossary—same exact words for sign, counter, and inspector.' },
    { label: 'Four Weathers', start: 7.1, end: 9.9, caption: 'Sunny, Breezy +15%, Rainy, Cold Snap', narration: 'Sunny stays baseline, Breezy surges fifteen percent, Rainy digs worms, Cold Snap chills.' },
    { label: 'Gold & Feeder', start: 9.9, end: 12.5, caption: '3x Golden Eggs, 45-coin Auto-Feeder', narration: 'A Golden Egg counts triple, and the forty-five coin Auto-Feeder doubles golden odds.' },
    { label: 'Sealed Crate', start: 12.5, end: 14.8, caption: 'Twenty-two slots checked, one crate sealed', narration: 'Every slot matches the glossary, so the inspector stamps pass and seals one clean crate.' },
    { label: 'Locked & Ready', start: 14.8, end: 17.0, caption: 'One vocabulary from yard to crate', narration: 'One shared glossary means display, rules, checks, and final bundle never drift apart.' }
  ];

  const rng = engine.createRNG(1103);
  const clouds = Array.from({ length: 4 }, (_, i) => ({
    x: i * 135 + rng() * 40,
    y: 34 + rng() * 22,
    s: 0.75 + rng() * 0.4,
    spd: 5 + rng() * 4
  }));
  const tufts = Array.from({ length: 14 }, (_, i) => ({
    x: 18 + i * 34 + (rng() - 0.5) * 12,
    y: 186 + rng() * 42,
    h: 5 + rng() * 5
  }));
  const raindrops = Array.from({ length: 18 }, () => ({
    x: rng() * 480,
    y: rng() * 240,
    spd: 120 + rng() * 60
  }));

  function p01(t, a, b) {
    return engine.clamp((t - a) / (b - a), 0, 1);
  }

  function rrect(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.lineTo(x + w - rr, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rr);
    ctx.lineTo(x + w, y + h - rr);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    ctx.lineTo(x + rr, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rr);
    ctx.lineTo(x, y + rr);
    ctx.quadraticCurveTo(x, y, x + rr, y);
    ctx.closePath();
  }

  function drawCloud(ctx, x, y, s) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(s, s);
    ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
    ctx.beginPath();
    ctx.arc(0, 0, 14, 0, Math.PI * 2);
    ctx.arc(14, -4, 16, 0, Math.PI * 2);
    ctx.arc(30, 0, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawEgg(ctx, x, y, r, gold, glow) {
    ctx.save();
    ctx.translate(x, y);
    if (gold && glow > 0) {
      ctx.fillStyle = 'rgba(255, 212, 71, ' + (0.3 * glow) + ')';
      ctx.beginPath();
      ctx.ellipse(0, 0, r * 1.45, r * 1.75, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = gold ? '#f5b82e' : '#f7efe1';
    ctx.strokeStyle = gold ? '#8c5a00' : '#b8a990';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.ellipse(0, 0, r * 0.82, r * 1.08, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = gold ? '#fff3b8' : '#ffffff';
    ctx.beginPath();
    ctx.ellipse(-r * 0.24, -r * 0.3, r * 0.18, r * 0.3, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawHen(ctx, x, y, bob, flip, color, shiver) {
    ctx.save();
    ctx.translate(x + shiver, y + bob);
    if (flip) ctx.scale(-1, 1);
    ctx.fillStyle = color;
    ctx.strokeStyle = '#4a3525';
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.ellipse(0, 0, 10, 7, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(8, -5, 4.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#d9483b';
    ctx.beginPath();
    ctx.arc(8, -9.5, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#f0a830';
    ctx.beginPath();
    ctx.moveTo(12, -5);
    ctx.lineTo(15.5, -3.5);
    ctx.lineTo(12, -2);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawHelper(ctx, x, y, hatColor, shirtColor, prop, bob, label, tagText, tagBad) {
    ctx.save();
    ctx.translate(x, y + bob);
    ctx.fillStyle = shirtColor;
    ctx.strokeStyle = '#3b2c20';
    ctx.lineWidth = 1.3;
    rrect(ctx, -10, -18, 20, 22, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#f6cfa9';
    ctx.beginPath();
    ctx.arc(0, -26, 8, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = hatColor;
    ctx.beginPath();
    ctx.ellipse(0, -32, 11, 3.2, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    rrect(ctx, -6, -38, 12, 6, 3);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#3b2c20';
    ctx.beginPath();
    ctx.arc(-2.5, -26, 1.1, 0, Math.PI * 2);
    ctx.arc(2.5, -26, 1.1, 0, Math.PI * 2);
    ctx.fill();
    if (prop === 'brush') {
      ctx.strokeStyle = '#7b4f2b';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(11, -6);
      ctx.lineTo(17, -18);
      ctx.stroke();
      ctx.fillStyle = '#e05a47';
      ctx.beginPath();
      ctx.arc(17, -19, 2.5, 0, Math.PI * 2);
      ctx.fill();
    } else if (prop === 'basket') {
      ctx.fillStyle = '#c98e46';
      ctx.strokeStyle = '#5c3b18';
      ctx.lineWidth = 1.2;
      rrect(ctx, 8, -14, 14, 10, 3);
      ctx.fill();
      ctx.stroke();
    } else if (prop === 'clip') {
      ctx.fillStyle = '#e8dcc8';
      ctx.strokeStyle = '#5c3b18';
      ctx.lineWidth = 1.2;
      rrect(ctx, 9, -17, 11, 14, 2);
      ctx.fill();
      ctx.stroke();
    }
    if (tagText) {
      ctx.fillStyle = tagBad ? '#fde8e8' : '#e6f6ec';
      ctx.strokeStyle = tagBad ? '#c0392b' : '#2e8540';
      ctx.lineWidth = 1.2;
      rrect(ctx, -30, -56, 60, 15, 4);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = tagBad ? '#991b1b' : '#1b5e20';
      ctx.font = 'bold 8.5px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(tagText, 0, -48.5);
    }
    if (label) {
      ctx.fillStyle = '#3b2c20';
      ctx.font = 'bold 8px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(label, 0, 14);
    }
    ctx.restore();
  }

  function drawBook(ctx, x, y, scale) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.fillStyle = '#7c3f1d';
    ctx.strokeStyle = '#3d1e0d';
    ctx.lineWidth = 1.6;
    rrect(ctx, -22, -15, 44, 30, 4);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#fff9eb';
    rrect(ctx, -18, -12, 17, 24, 2);
    ctx.fill();
    rrect(ctx, 1, -12, 17, 24, 2);
    ctx.fill();
    ctx.fillStyle = '#d49a2a';
    ctx.font = 'bold 7.5px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('GLOSSARY', 0, -19);
    ctx.restore();
  }

  function drawFeeder(ctx, x, y, active, pulse) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#8b5a2b';
    ctx.strokeStyle = '#4a2e12';
    ctx.lineWidth = 1.4;
    rrect(ctx, -16, -34, 32, 26, 3);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#b57b3c';
    ctx.beginPath();
    ctx.moveTo(-20, -34);
    ctx.lineTo(0, -44);
    ctx.lineTo(20, -34);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = active ? '#f5b82e' : '#d2c2a8';
    rrect(ctx, -12, -8, 24, 8, 2);
    ctx.fill();
    ctx.stroke();
    if (active) {
      ctx.fillStyle = 'rgba(245, 184, 46, ' + (0.25 + 0.2 * pulse) + ')';
      ctx.beginPath();
      ctx.arc(0, -21, 18, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = '#fff9eb';
    ctx.font = 'bold 7.5px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('45c', 0, -20);
    ctx.restore();
  }

  function drawCrate(ctx, x, y, filledCount, stamped) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#c89250';
    ctx.strokeStyle = '#5c3b18';
    ctx.lineWidth = 1.6;
    rrect(ctx, -46, -26, 92, 46, 4);
    ctx.fill();
    ctx.stroke();
    const cols = 11;
    const rows = 2;
    let idx = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const sx = -39 + c * 7.2;
        const sy = -18 + r * 14;
        ctx.fillStyle = idx < filledCount ? '#52b788' : '#8c6239';
        rrect(ctx, sx, sy, 5.5, 10, 1.5);
        ctx.fill();
        idx++;
      }
    }
    if (stamped) {
      ctx.save();
      ctx.rotate(-0.14);
      ctx.fillStyle = 'rgba(27, 94, 32, 0.9)';
      rrect(ctx, -22, -9, 44, 16, 3);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 9px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText('PASS 22', 0, -1);
      ctx.restore();
    }
    ctx.restore();
  }

  return engine.mount(container, {
    duration: DURATION,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      // 1. Full-bleed sky & ground painted BEFORE camera transform
      const wPhase = t >= 7.1 && t < 9.9 ? (t - 7.1) / 2.8 : -1;
      let skyTop = '#7ec8f2';
      let skyBot = '#d6f0ff';
      let groundTop = '#78b856';
      let groundBot = '#568d3a';
      if (wPhase >= 0.5 && wPhase < 0.75) {
        skyTop = '#6c8599';
        skyBot = '#a8bcc9';
      } else if (wPhase >= 0.75) {
        skyTop = '#9ec4db';
        skyBot = '#e3f2fa';
        groundTop = '#9cc4a7';
        groundBot = '#78a384';
      }
      const skyGrad = ctx.createLinearGradient(0, 0, 0, 168);
      skyGrad.addColorStop(0, skyTop);
      skyGrad.addColorStop(1, skyBot);
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, 480, 170);

      const gGrad = ctx.createLinearGradient(0, 168, 0, 270);
      gGrad.addColorStop(0, groundTop);
      gGrad.addColorStop(1, groundBot);
      ctx.fillStyle = gGrad;
      ctx.fillRect(0, 168, 480, 102);

      for (const cl of clouds) {
        const cx = ((cl.x + liveT * cl.spd) % 560) - 40;
        drawCloud(ctx, cx, cl.y, cl.s);
      }

      // 2. Smooth camera pan & zoom
      let camX = 240;
      let camY = 135;
      let camZoom = 1.0;
      if (t < 2.3) {
        const u = p01(t, 0, 2.3);
        camX = engine.lerp(225, 250, u);
        camZoom = 1.05;
      } else if (t < 4.6) {
        const u = p01(t, 2.3, 4.6);
        camX = engine.lerp(250, 215, u);
        camY = 128;
        camZoom = 1.14;
      } else if (t < 7.1) {
        const u = engine.easeSpring(p01(t, 4.6, 5.4));
        camX = engine.lerp(215, 240, u);
        camY = 135;
        camZoom = engine.lerp(1.14, 1.04, u);
      } else if (t < 9.9) {
        camX = 240;
        camY = 128;
        camZoom = 1.06;
      } else if (t < 12.5) {
        const u = engine.smoothstep(9.9, 10.7, t);
        camX = engine.lerp(240, 278, u);
        camY = 142;
        camZoom = engine.lerp(1.06, 1.16, u);
      } else if (t < 14.8) {
        const u = engine.smoothstep(12.5, 13.3, t);
        camX = engine.lerp(278, 240, u);
        camY = 146;
        camZoom = engine.lerp(1.16, 1.1, u);
      } else {
        const u = engine.smoothstep(14.8, 15.6, t);
        camX = 240;
        camY = engine.lerp(146, 135, u);
        camZoom = engine.lerp(1.1, 1.0, u);
      }

      ctx.save();
      ctx.translate(240, 135);
      ctx.scale(camZoom, camZoom);
      ctx.translate(-camX, -camY);

      // Fence & grass tufts
      ctx.fillStyle = '#d9c2a3';
      ctx.fillRect(-30, 154, 540, 4);
      ctx.fillRect(-30, 164, 540, 4);
      for (let fx = -20; fx <= 500; fx += 38) {
        ctx.fillStyle = '#c5a882';
        ctx.fillRect(fx, 146, 5, 26);
      }
      ctx.strokeStyle = '#3f7028';
      ctx.lineWidth = 1.4;
      for (const tf of tufts) {
        const sway = Math.sin(liveT * 2.4 + tf.x * 0.1) * 2.2;
        ctx.beginPath();
        ctx.moveTo(tf.x, tf.y);
        ctx.lineTo(tf.x + sway, tf.y - tf.h);
        ctx.stroke();
      }

      // Farm stand table
      ctx.fillStyle = '#a46934';
      ctx.strokeStyle = '#523012';
      ctx.lineWidth = 1.5;
      rrect(ctx, 138, 174, 204, 14, 3);
      ctx.fill();
      ctx.stroke();
      ctx.fillRect(152, 188, 10, 26);
      ctx.fillRect(318, 188, 10, 26);

      // Beat 1 & 2: Confused helpers + blowing sticky note
      if (t < 7.1) {
        const isLocked = t >= 4.6;
        const lockU = isLocked ? engine.easeSpring(p01(t, 4.6, 5.5)) : 0;
        const j1 = isLocked ? 0 : engine.boilOffset(liveT, 1, 2.2);
        const j2 = isLocked ? 0 : engine.boilOffset(liveT, 2, 2.2);
        const j3 = isLocked ? 0 : engine.boilOffset(liveT, 3, 2.2);

        drawHelper(ctx, 128, 166, '#d9534f', '#e67e22', 'brush', j1, 'Painter', isLocked ? 'Breezy +15%' : 'Gusty?', !isLocked);
        drawHelper(ctx, 240, 166, '#3b82f6', '#60a5fa', 'basket', j2, 'Counter', isLocked ? 'Golden 3x' : '+10%?', !isLocked);
        drawHelper(ctx, 352, 166, '#2e8540', '#52b788', 'clip', j3, 'Inspector', isLocked ? '22 Slots' : 'Mismatch!', !isLocked);

        if (t >= 2.3 && t < 4.6) {
          const nu = p01(t, 2.3, 4.6);
          const nx = engine.lerp(200, 390, nu);
          const ny = 128 - Math.sin(nu * Math.PI * 2) * 26 - nu * 34;
          ctx.save();
          ctx.translate(nx, ny);
          ctx.rotate(nu * 1.4);
          ctx.fillStyle = '#fff08a';
          ctx.strokeStyle = '#b59d24';
          ctx.fillRect(-14, -10, 28, 20);
          ctx.strokeRect(-14, -10, 28, 20);
          ctx.fillStyle = '#5c4b00';
          ctx.font = 'bold 7px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('10%?', 0, 2);
          ctx.restore();
        }

        if (isLocked) {
          const bookY = engine.lerp(60, 164, lockU);
          drawBook(ctx, 240, bookY, 0.8 + 0.25 * lockU);
          if (lockU > 0.5) {
            const ring = (lockU - 0.5) * 2;
            ctx.strokeStyle = 'rgba(245, 184, 46, ' + (1 - ring) + ')';
            ctx.lineWidth = 2.5;
            ctx.beginPath();
            ctx.ellipse(240, 168, 30 + ring * 130, 12 + ring * 26, 0, 0, Math.PI * 2);
            ctx.stroke();
          }
        }
      }

      // Beat 4: Four deterministic weathers
      if (t >= 7.1 && t < 9.9) {
        const idx = Math.min(3, Math.floor(wPhase * 4));
        const names = ['Sunny', 'Breezy (+15%)', 'Rainy (Worms)', 'Cold Snap'];
        const colors = ['#f59e0b', '#0284c7', '#475569', '#2563eb'];

        // Sun / wind / rain / frost
        if (idx === 0) {
          ctx.fillStyle = '#ffd43b';
          ctx.beginPath();
          ctx.arc(380, 68, 20 + Math.sin(liveT * 4) * 1.5, 0, Math.PI * 2);
          ctx.fill();
        } else if (idx === 1) {
          ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
          ctx.lineWidth = 2;
          for (let i = 0; i < 3; i++) {
            const wx = ((liveT * 140 + i * 140) % 440) + 20;
            ctx.beginPath();
            ctx.moveTo(wx, 65 + i * 22);
            ctx.lineTo(wx + 48, 65 + i * 22);
            ctx.stroke();
          }
        } else if (idx === 2) {
          ctx.strokeStyle = '#60a5fa';
          ctx.lineWidth = 1.5;
          for (const rd of raindrops) {
            const ry = (rd.y + liveT * rd.spd) % 210;
            ctx.beginPath();
            ctx.moveTo(rd.x, ry);
            ctx.lineTo(rd.x - 4, ry + 10);
            ctx.stroke();
          }
          // Worm on ground
          ctx.strokeStyle = '#e07a5f';
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(190, 206);
          ctx.quadraticCurveTo(198, 200 + Math.sin(liveT * 6) * 3, 206, 206);
          ctx.stroke();
        } else {
          ctx.fillStyle = '#ffffff';
          for (let i = 0; i < 12; i++) {
            const fx = 60 + i * 32;
            const fy = (45 + i * 19 + liveT * 30) % 165;
            ctx.beginPath();
            ctx.arc(fx, fy, 2.5, 0, Math.PI * 2);
            ctx.fill();
          }
        }

        const shiver = idx === 3 ? Math.sin(liveT * 35) * 2.0 : 0;
        drawHen(ctx, 160, 198, Math.abs(Math.sin(liveT * 4)) * -3, false, '#e89d54', shiver);
        drawHen(ctx, 315, 202, Math.abs(Math.cos(liveT * 4)) * -3, true, '#f2e8cf', shiver);
        drawBook(ctx, 240, 162, 0.95);

        ctx.fillStyle = '#ffffff';
        ctx.strokeStyle = colors[idx];
        ctx.lineWidth = 2;
        rrect(ctx, 158, 54, 164, 28, 8);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = colors[idx];
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(names[idx], 240, 68);
      }

      // Beat 5: Golden Egg (3x) & 45-coin Auto-Feeder
      if (t >= 9.9 && t < 12.5) {
        const fu = p01(t, 9.9, 11.1);
        const active = t >= 10.9;
        const pulse = Math.sin(liveT * 6) * 0.5 + 0.5;
        drawFeeder(ctx, 305, 174, active, pulse);

        if (!active) {
          const cy = engine.lerp(82, 134, fu);
          ctx.fillStyle = '#f5b82e';
          ctx.strokeStyle = '#8c5a00';
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(305, cy, 9, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = '#5c3b00';
          ctx.font = 'bold 8px sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText('45', 305, cy);
        }

        drawHen(ctx, 215, 196, Math.abs(Math.sin(liveT * 5)) * -4, false, '#d97736', 0);
        const eggPop = engine.easeSpring(p01(t, 10.9, 11.7));
        drawEgg(ctx, 250, 194 - eggPop * 18, 11 * (0.4 + 0.6 * eggPop), true, pulse);

        ctx.fillStyle = '#fff9eb';
        ctx.strokeStyle = '#d49a2a';
        ctx.lineWidth = 1.8;
        rrect(ctx, 194, 114, 152, 24, 6);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = '#8c5a00';
        ctx.font = 'bold 10.5px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('Golden Egg = 3x | 16%', 270, 126);
      }

      // Beat 6 & 7: 22-slot Market Crate & Finale
      if (t >= 12.5) {
        const fillU = p01(t, 12.5, 14.0);
        const filled = Math.round(fillU * 22);
        const stamped = t >= 14.0;
        drawCrate(ctx, 240, 162, filled, stamped);

        if (t >= 14.8) {
          drawHelper(ctx, 118, 168, '#d9534f', '#e67e22', 'brush', engine.boilOffset(liveT, 4, 1.2), 'UI', 'Synced', false);
          drawHelper(ctx, 362, 168, '#2e8540', '#52b788', 'clip', engine.boilOffset(liveT, 5, 1.2), 'Checks', 'Synced', false);
          drawEgg(ctx, 240, 122 + Math.sin(liveT * 3) * 2.5, 11, true, 0.8);
          drawHen(ctx, 174, 204, Math.abs(Math.sin(liveT * 4)) * -2, false, '#e89d54', 0);
          drawHen(ctx, 306, 204, Math.abs(Math.cos(liveT * 4)) * -2, true, '#f2e8cf', 0);
        } else {
          drawHelper(ctx, 336, 168, '#2e8540', '#52b788', 'clip', 0, 'Inspector', stamped ? 'PASS 22' : 'Checking', false);
        }
      }

      ctx.restore();
      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
