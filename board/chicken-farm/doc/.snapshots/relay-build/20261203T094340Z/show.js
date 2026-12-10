export function mountShow(container, engine, meta) {
  const duration = 20.0;
  const beats = [
    { label: "Hook: Loose Kitchen Trays", start: 0, end: 2.4, caption: "Three loose trays on the counter", narration: "Three open kitchen trays hold our lunch—that's the separate source files." },
    { label: "Pack Into One Box", start: 2.4, end: 4.8, caption: "Sealed into one lunchbox", narration: "The Lunchbox Packer seals all three inside one box—that's build.mjs." },
    { label: "Naive Counter Check", start: 4.8, end: 7.2, caption: "Checking trays, not the box", narration: "A lazy checker only inspects the counter trays and waves it through." },
    { label: "Stale & Missing Inside", start: 7.2, end: 9.8, caption: "Stale leftovers, missing fork!", narration: "Crack open the sealed lunchbox: yesterday's stale bread hid missing items!" },
    { label: "Wild Spice Drift", start: 9.8, end: 12.2, caption: "Same recipe, mismatched flavor", narration: "Worse, a random spice slip makes identical recipes taste completely different." },
    { label: "Inspect The Sealed Box", start: 12.2, end: 14.8, caption: "All 22 slots verified inside", narration: "So the Strict Inspector checks the sealed lunchbox—that's verify.mjs counting twenty-two items." },
    { label: "Twin Taster Replay", start: 14.8, end: 17.4, caption: "Two isolated booths, identical bites", narration: "Twin tasters replay the exact same recipe in isolated booths—that's node:vm." },
    { label: "Payoff: Verified Bundle", start: 17.4, end: 20.0, caption: "farm.html: complete and deterministic", narration: "Every bite matches, proving farm.html ships complete and deterministic every time." }
  ];

  const clamp01 = (v) => Math.max(0, Math.min(1, v));
  const lerp = (a, b, p) => a + (b - a) * p;
  const easeOut = (p) => 1 - Math.pow(1 - clamp01(p), 3);
  const easeInOut = (p) => {
    const x = clamp01(p);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };

  function rrect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function drawTag(ctx, text, x, y, bg, fg) {
    ctx.save();
    ctx.font = "bold 9px system-ui, sans-serif";
    const w = ctx.measureText(text).width + 12;
    const h = 15;
    ctx.fillStyle = bg;
    rrect(ctx, x - w / 2, y - h / 2, w, h, 4);
    ctx.fill();
    ctx.fillStyle = fg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y + 0.5);
    ctx.restore();
  }

  function drawKitchenBackdrop(ctx, liveT) {
    const wall = ctx.createLinearGradient(0, 0, 0, 190);
    wall.addColorStop(0, "#fef6e4");
    wall.addColorStop(1, "#f3e5cc");
    ctx.fillStyle = wall;
    ctx.fillRect(-120, -60, 720, 260);

    ctx.strokeStyle = "rgba(180, 145, 100, 0.22)";
    ctx.lineWidth = 1;
    for (let x = -100; x <= 580; x += 32) {
      ctx.beginPath();
      ctx.moveTo(x, 34);
      ctx.lineTo(x, 186);
      ctx.stroke();
    }
    for (let y = 54; y <= 186; y += 26) {
      ctx.beginPath();
      ctx.moveTo(-120, y);
      ctx.lineTo(600, y);
      ctx.stroke();
    }

    ctx.fillStyle = "#d8a46c";
    ctx.fillRect(-120, 185, 720, 12);
    ctx.fillStyle = "#c1884e";
    ctx.fillRect(-120, 197, 720, 130);
    ctx.fillStyle = "rgba(255,255,255,0.22)";
    ctx.fillRect(-120, 185, 720, 3);

    const sunPulse = 0.06 + 0.02 * Math.sin(liveT * 1.5);
    ctx.fillStyle = "rgba(255, 224, 150, " + sunPulse + ")";
    ctx.beginPath();
    ctx.arc(400, 75, 95, 0, Math.PI * 2);
    ctx.fill();
  }

  function drawSteam(ctx, x, y, liveT, seed) {
    ctx.save();
    ctx.strokeStyle = "rgba(255, 255, 255, 0.72)";
    ctx.lineWidth = 2;
    ctx.lineCap = "round";
    for (let i = 0; i < 2; i++) {
      const phase = liveT * 2.2 + seed + i * 1.6;
      const drift = Math.sin(phase) * 4;
      const rise = ((phase * 8) % 16);
      ctx.globalAlpha = 0.7 * (1 - rise / 16);
      ctx.beginPath();
      ctx.moveTo(x + (i - 0.5) * 12, y - rise);
      ctx.quadraticCurveTo(x + (i - 0.5) * 12 + drift, y - rise - 7, x + (i - 0.5) * 12 - drift * 0.5, y - rise - 14);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawTray(ctx, x, y, kind, fillPct, liveT) {
    ctx.save();
    ctx.fillStyle = "rgba(90, 50, 20, 0.16)";
    rrect(ctx, x - 31, y - 3, 62, 10, 4);
    ctx.fill();

    ctx.fillStyle = "#cbd5e1";
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 2;
    rrect(ctx, x - 30, y - 22, 60, 22, 5);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#f8fafc";
    rrect(ctx, x - 25, y - 18, 50, 14, 3);
    ctx.fill();

    if (fillPct > 0.05) {
      ctx.save();
      ctx.translate(x, y - 11);
      ctx.scale(fillPct, fillPct);
      if (kind === "sandwich") {
        ctx.fillStyle = "#f59e0b";
        rrect(ctx, -16, -9, 32, 7, 3);
        ctx.fill();
        ctx.fillStyle = "#22c55e";
        rrect(ctx, -17, -3, 34, 4, 2);
        ctx.fill();
        ctx.fillStyle = "#fbbf24";
        rrect(ctx, -16, 1, 32, 6, 3);
        ctx.fill();
      } else if (kind === "garnish") {
        ctx.fillStyle = "#16a34a";
        ctx.beginPath();
        ctx.arc(-8, -2, 6, 0, Math.PI * 2);
        ctx.arc(0, -4, 7, 0, Math.PI * 2);
        ctx.arc(9, -1, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#f43f5e";
        ctx.beginPath();
        ctx.arc(-4, 0, 3.5, 0, Math.PI * 2);
        ctx.arc(6, -2, 3.5, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = "#ef4444";
        rrect(ctx, -14, -6, 28, 10, 5);
        ctx.fill();
        ctx.fillStyle = "#fca5a5";
        ctx.beginPath();
        ctx.ellipse(-4, -3, 6, 2, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      drawSteam(ctx, x, y - 24, liveT, x * 0.1);
    }

    const labels = { sandwich: "Tray 1", garnish: "Tray 2", sauce: "Tray 3" };
    drawTag(ctx, labels[kind], x, y + 12, "#334155", "#f8fafc");
    ctx.restore();
  }

  function drawLunchbox(ctx, x, y, lidOpen01, tint, labelText) {
    ctx.save();
    ctx.translate(x, y);

    ctx.fillStyle = "rgba(70, 40, 15, 0.2)";
    rrect(ctx, -46, -4, 92, 10, 4);
    ctx.fill();

    ctx.fillStyle = tint || "#3b82f6";
    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 2.2;
    rrect(ctx, -44, -44, 88, 44, 7);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#e2e8f0";
    rrect(ctx, -38, -38, 76, 32, 4);
    ctx.fill();

    ctx.save();
    ctx.translate(-44, -44);
    ctx.rotate(-lidOpen01 * 1.45);
    ctx.fillStyle = tint || "#2563eb";
    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 2.2;
    rrect(ctx, 0, -14, 88, 15, 6);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#94a3b8";
    rrect(ctx, 32, -20, 24, 6, 3);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    if (lidOpen01 < 0.15) {
      ctx.fillStyle = "#fbbf24";
      ctx.strokeStyle = "#1e293b";
      ctx.lineWidth = 1.6;
      rrect(ctx, -10, -47, 20, 9, 3);
      ctx.fill();
      ctx.stroke();
    }

    if (labelText) {
      drawTag(ctx, labelText, 0, 12, "#1e293b", "#f8fafc");
    }
    ctx.restore();
  }

  function drawInspector(ctx, x, y, mode, liveT) {
    ctx.save();
    ctx.translate(x, y);
    const bob = Math.sin(liveT * 3.5) * 1.5;
    ctx.translate(0, bob);

    ctx.fillStyle = mode === "sleepy" ? "#94a3b8" : "#1e3a8a";
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 2;
    rrect(ctx, -20, -48, 40, 48, 10);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "#fed7aa";
    ctx.beginPath();
    ctx.arc(0, -64, 18, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = mode === "sleepy" ? "#64748b" : "#1d4ed8";
    rrect(ctx, -18, -86, 36, 12, 4);
    ctx.fill();
    ctx.stroke();
    rrect(ctx, -12, -77, 32, 5, 2);
    ctx.fill();
    ctx.stroke();

    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 2;
    if (mode === "sleepy") {
      ctx.beginPath();
      ctx.moveTo(-9, -64); ctx.lineTo(-3, -64);
      ctx.moveTo(3, -64); ctx.lineTo(9, -64);
      ctx.stroke();
    } else {
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(-6, -64, 4.5, 0, Math.PI * 2);
      ctx.arc(6, -64, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      ctx.arc(-5, -64, 2, 0, Math.PI * 2);
      ctx.arc(7, -64, 2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      drawKitchenBackdrop(ctx, liveT);

      let camX = 0, camY = 0, camZoom = 1;
      if (t < 2.4) {
        const p = easeOut(t / 1.1);
        camX = lerp(-26, 0, p);
        camZoom = lerp(1.08, 1.0, p);
      } else if (t < 4.8) {
        const p = easeInOut((t - 2.4) / 1.4);
        camX = lerp(0, 12, p);
        camZoom = lerp(1.0, 1.08, p);
      } else if (t < 7.2) {
        const p = easeInOut((t - 4.8) / 0.9);
        camX = lerp(12, -42, p);
        camY = lerp(0, 4, p);
        camZoom = lerp(1.08, 1.15, p);
      } else if (t < 9.8) {
        const p = easeInOut((t - 7.2) / 0.8);
        camX = lerp(-42, 52, p);
        camY = lerp(4, 6, p);
        camZoom = lerp(1.15, 1.24, p);
      } else if (t < 12.2) {
        const p = easeOut((t - 9.8) / 0.7);
        camX = lerp(52, 0, p);
        camY = lerp(6, 0, p);
        camZoom = lerp(1.24, 1.05, p);
      } else if (t < 14.8) {
        const p = easeInOut((t - 12.2) / 0.7);
        camX = lerp(0, 22, p);
        camY = lerp(0, 4, p);
        camZoom = lerp(1.05, 1.20, p);
      } else if (t < 17.4) {
        const p = easeOut((t - 14.8) / 0.7);
        camX = lerp(22, 0, p);
        camY = lerp(4, -2, p);
        camZoom = lerp(1.20, 1.0, p);
      } else {
        const p = easeOut((t - 17.4) / 1.2);
        camX = 0;
        camY = 0;
        camZoom = lerp(1.06, 1.0, p);
      }

      const doScene = () => {
        // Beats 0..1: Trays + Packer + Lunchbox
        if (t < 4.8) {
          const packP = t < 2.4 ? 0 : clamp01((t - 2.4) / 2.4);
          const fillPct = t < 2.4 ? 1 : clamp01(1 - (packP - 0.1) * 1.8);
          drawTray(ctx, 82, 185, "sandwich", fillPct, liveT);
          drawTray(ctx, 162, 185, "garnish", fillPct, liveT);
          drawTray(ctx, 242, 185, "sauce", fillPct, liveT);

          const lidOpen = t < 2.4 ? 0.92 : clamp01(0.92 - Math.max(0, packP - 0.55) * 2.8);
          const slamY = (packP > 0.85 && packP < 0.96) ? Math.sin((packP - 0.85) * 40) * 3 : 0;
          drawLunchbox(ctx, 365, 185 + slamY, lidOpen, "#3b82f6", "Lunchbox");

          if (t >= 2.4) {
            const armY = packP < 0.5 ? lerp(38, 120, easeOut(packP * 2)) : lerp(120, 38, easeInOut((packP - 0.5) * 2));
            const armX = lerp(160, 365, easeInOut(clamp01((packP - 0.25) * 1.8)));
            ctx.strokeStyle = "#475569";
            ctx.lineWidth = 6;
            ctx.beginPath();
            ctx.moveTo(armX, 20);
            ctx.lineTo(armX, armY);
            ctx.stroke();
            ctx.fillStyle = "#f59e0b";
            ctx.strokeStyle = "#1e293b";
            ctx.lineWidth = 2;
            rrect(ctx, armX - 18, armY - 6, 36, 14, 4);
            ctx.fill();
            ctx.stroke();
            drawTag(ctx, "Packer", armX, armY - 16, "#0f172a", "#fbbf24");

            if (packP > 0.25 && packP < 0.72) {
              const flyP = (packP - 0.25) / 0.47;
              const fx = lerp(162, 365, flyP);
              const fy = lerp(165, 155, flyP) - Math.sin(flyP * Math.PI) * 48;
              ctx.fillStyle = "#22c55e";
              ctx.beginPath();
              ctx.arc(fx, fy, 7, 0, Math.PI * 2);
              ctx.fill();
              ctx.fillStyle = "#f59e0b";
              ctx.beginPath();
              ctx.arc(fx - 10, fy + 5, 6, 0, Math.PI * 2);
              ctx.fill();
            }
            if (packP > 0.84) {
              engine.drawSparks(ctx, 365, 140, (packP - 0.84) * 6, "#fbbf24");
            }
          }
        }

        // Beat 2: Naive Counter Check
        else if (t < 7.2) {
          const p = (t - 4.8) / 2.4;
          drawTray(ctx, 82, 185, "sandwich", 0.9, liveT);
          drawTray(ctx, 162, 185, "garnish", 0.9, liveT);
          drawTray(ctx, 242, 185, "sauce", 0.9, liveT);
          drawLunchbox(ctx, 385, 185, 0, "#3b82f6", "Sealed Box");

          drawInspector(ctx, 155, 152, "sleepy", liveT);
          const stampP = clamp01((p - 0.25) * 2.2);
          const stampY = lerp(95, 152, engine.easeSpring(stampP));
          ctx.fillStyle = "#22c55e";
          ctx.strokeStyle = "#14532d";
          ctx.lineWidth = 2;
          rrect(ctx, 185, stampY, 34, 16, 4);
          ctx.fill();
          ctx.stroke();
          if (stampP > 0.7) {
            drawTag(ctx, "OK!", 202, 174, "#16a34a", "#ffffff");
          }
        }

        // Beat 3: Stale & Missing Inside
        else if (t < 9.8) {
          const p = (t - 7.2) / 2.6;
          const openP = engine.easeSpring(clamp01(p * 2.2));
          drawTray(ctx, 75, 185, "sandwich", 0.5, liveT);
          drawTray(ctx, 145, 185, "garnish", 0.5, liveT);

          const shake = p < 0.35 ? engine.boilOffset(liveT, 7, 3) : 0;
          drawLunchbox(ctx, 305 + shake, 185, openP * 1.05, "#3b82f6", "Lunchbox");

          if (openP > 0.4) {
            ctx.save();
            ctx.translate(305, 164);
            ctx.fillStyle = "#65a30d";
            ctx.strokeStyle = "#365314";
            ctx.lineWidth = 2;
            rrect(ctx, -30, -10, 28, 20, 4);
            ctx.fill();
            ctx.stroke();
            drawTag(ctx, "STALE", -16, -20, "#84cc16", "#1a2e05");

            ctx.strokeStyle = "#ef4444";
            ctx.setLineDash([4, 3]);
            ctx.lineWidth = 2;
            rrect(ctx, 6, -10, 26, 20, 4);
            ctx.stroke();
            ctx.setLineDash([]);
            drawTag(ctx, "MISSING", 19, -20, "#ef4444", "#ffffff");
            ctx.restore();
          }
        }

        // Beat 4: Wild Spice Drift
        else if (t < 12.2) {
          const p = (t - 9.8) / 2.4;
          const jiggleA = p > 0.25 && p < 0.7 ? engine.boilOffset(liveT * 2, 11, 2.5) : 0;
          const jiggleB = p > 0.25 && p < 0.7 ? engine.boilOffset(liveT * 2, 23, 3.2) : 0;
          const tintB = p > 0.65 ? "#ef4444" : "#3b82f6";

          drawLunchbox(ctx, 130 + jiggleA, 185, 0, "#22c55e", "Box A");
          drawLunchbox(ctx, 350 + jiggleB, 185, 0, tintB, "Box B");

          ctx.fillStyle = "#fffbeb";
          ctx.strokeStyle = "#d97706";
          ctx.lineWidth = 2;
          rrect(ctx, 212, 92, 56, 36, 5);
          ctx.fill();
          ctx.stroke();
          drawTag(ctx, "Recipe #1", 240, 110, "#fef3c7", "#92400e");

          if (p > 0.3 && p < 0.75) {
            const pepY = lerp(52, 146, easeOut((p - 0.3) / 0.45));
            ctx.fillStyle = "#dc2626";
            ctx.beginPath();
            ctx.arc(350, pepY, 6, 0, Math.PI * 2);
            ctx.fill();
          }
          if (p > 0.68) {
            drawTag(ctx, "MILD", 130, 122, "#16a34a", "#ffffff");
            drawTag(ctx, "SPICY!", 350, 122, "#dc2626", "#ffffff");
          }
        }

        // Beat 5: Inspect The Sealed Box (22 slots)
        else if (t < 14.8) {
          const p = (t - 12.2) / 2.6;
          drawInspector(ctx, 125, 185, "strict", liveT);
          drawTag(ctx, "Inspector", 125, 82, "#1e3a8a", "#ffffff");

          ctx.save();
          ctx.translate(295, 142);
          ctx.fillStyle = "#1e293b";
          ctx.strokeStyle = "#0f172a";
          ctx.lineWidth = 2.5;
          rrect(ctx, -95, -52, 190, 96, 8);
          ctx.fill();
          ctx.stroke();

          const litCount = Math.floor(clamp01(p * 1.15) * 22);
          let idx = 0;
          for (let r = 0; r < 2; r++) {
            for (let c = 0; c < 11; c++) {
              const sx = -84 + c * 15.5;
              const sy = -36 + r * 36;
              const ok = idx < litCount;
              ctx.fillStyle = ok ? "#22c55e" : "#475569";
              rrect(ctx, sx, sy, 12, 26, 3);
              ctx.fill();
              idx++;
            }
          }
          drawTag(ctx, litCount + "/22 Slots", 0, 56, "#0f172a", "#4ade80");
          ctx.restore();
        }

        // Beat 6: Twin Taster Replay
        else if (t < 17.4) {
          const p = (t - 14.8) / 2.6;
          const drawBooth = (bx, label) => {
            ctx.save();
            ctx.translate(bx, 185);
            ctx.fillStyle = "rgba(224, 242, 254, 0.72)";
            ctx.strokeStyle = "#0284c7";
            ctx.lineWidth = 2.5;
            rrect(ctx, -56, -110, 112, 110, 8);
            ctx.fill();
            ctx.stroke();

            drawInspector(ctx, 0, 0, "strict", liveT);
            ctx.fillStyle = "#0f172a";
            rrect(ctx, -19, -70, 38, 10, 3);
            ctx.fill();
            drawTag(ctx, label, 0, 12, "#0369a1", "#ffffff");

            if (p > 0.52) {
              const cardY = lerp(-20, -92, engine.easeSpring(clamp01((p - 0.52) * 3)));
              drawTag(ctx, "MATCH!", 0, cardY, "#16a34a", "#ffffff");
            }
            ctx.restore();
          };

          drawBooth(115, "Booth 1");
          drawBooth(365, "Booth 2");

          ctx.fillStyle = "#fffbeb";
          ctx.strokeStyle = "#d97706";
          ctx.lineWidth = 2;
          rrect(ctx, 208, 66, 64, 34, 6);
          ctx.fill();
          ctx.stroke();
          drawTag(ctx, "Recipe #1", 240, 83, "#fef3c7", "#92400e");

          ctx.strokeStyle = "#f59e0b";
          ctx.lineWidth = 2;
          ctx.setLineDash([4, 3]);
          ctx.beginPath();
          ctx.moveTo(208, 83); ctx.lineTo(171, 105);
          ctx.moveTo(272, 83); ctx.lineTo(309, 105);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        // Beat 7: Payoff: Verified Bundle
        else {
          const p = (t - 17.4) / 2.6;
          const slideX = lerp(155, 290, easeOut(clamp01(p * 1.4)));

          ctx.fillStyle = "#94a3b8";
          ctx.strokeStyle = "#475569";
          ctx.lineWidth = 2;
          rrect(ctx, 100, 182, 280, 14, 4);
          ctx.fill();
          ctx.stroke();

          drawLunchbox(ctx, slideX, 182, 0, "#22c55e", "farm.html");

          ctx.save();
          ctx.translate(slideX + 26, 150);
          ctx.fillStyle = "#fbbf24";
          ctx.strokeStyle = "#92400e";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(0, 0, 13, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = "#92400e";
          ctx.font = "bold 11px system-ui, sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText("OK", 0, 0.5);
          ctx.restore();

          if (p > 0.3) {
            engine.drawSparks(ctx, slideX, 132, (p - 0.3) * 1.5, "#fbbf24");
          }
        }
      };

      if (engine.withCamera) {
        engine.withCamera(ctx, { x: camX, y: camY, zoom: camZoom }, doScene);
      } else {
        doScene();
      }

      if (engine.drawVignette) engine.drawVignette(ctx, 0.14);
      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
