export function mountShow(container, engine, meta) {
  const duration = 21.2;
  const beats = [
    { label: "Loose Kitchen Chaos", start: 0, end: 2.4, caption: "Loose pieces spill fast", narration: "Carrying loose trays, wrappers, and spinners outside? That's loose source files." },
    { label: "Seal the Lunchbox", start: 2.4, end: 4.8, caption: "Packed into one box", narration: "The Lunchbox Sealer locks all three inside—that's build.mjs packing farm.html." },
    { label: "The Countertop Shortcut", start: 4.8, end: 7.4, caption: "Checking the counter only", narration: "Checking only the counter? That's trusting loose files without checking farm.html." },
    { label: "Stale Box Trap", start: 7.4, end: 10.2, caption: "Missing new upgrades!", narration: "Open the sealed lunchbox and—uh oh—the new upgrades are missing!" },
    { label: "Inspect Inside the Box", start: 10.2, end: 13.0, caption: "Verify all 22 slots", narration: "The Lunchbox Inspector checks inside the box—that's verify.mjs scanning farm.html." },
    { label: "Two Clean Plates", start: 13.0, end: 15.8, caption: "Two isolated test runs", narration: "Two clean plates run the same seed—those are isolated VM realms." },
    { label: "Flat Paper Photocopies", start: 15.8, end: 18.4, caption: "Plain snapshots match cleanly", narration: "Flat photocopies strip plate quirks—that's JSON snapshots proving exact determinism." },
    { label: "Cleared for Camp", start: 18.4, end: 21.2, caption: "Bundled and verified!", narration: "One self-contained farm.html, verified by verify.mjs—ready for release every time." }
  ];

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, p) => a + (b - a) * clamp(p, 0, 1);
  const smooth = (p) => { const c = clamp(p, 0, 1); return c * c * (3 - 2 * c); };
  const rng = engine.createRNG(2204);
  const dust = Array.from({ length: 14 }, () => ({ x: rng() * 480, y: 42 + rng() * 115, r: 1 + rng() * 1.6, s: 0.4 + rng() * 0.8 }));

  function rr(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function labelTag(ctx, text, x, y, bg, fg) {
    ctx.save();
    ctx.font = "bold 8px system-ui, sans-serif";
    const w = ctx.measureText(text).width + 10;
    rr(ctx, x - w / 2, y - 7, w, 14, 4);
    ctx.fillStyle = bg;
    ctx.fill();
    ctx.fillStyle = fg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x, y + 0.5);
    ctx.restore();
  }

  function drawKitchenBg(ctx, liveT) {
    const wall = ctx.createLinearGradient(0, 0, 0, 170);
    wall.addColorStop(0, "#FFF7E8");
    wall.addColorStop(1, "#FBE2BE");
    ctx.fillStyle = wall;
    ctx.fillRect(0, 0, 480, 270);

    ctx.strokeStyle = "rgba(214, 174, 128, 0.25)";
    ctx.lineWidth = 1;
    for (let y = 44; y < 168; y += 22) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(480, y); ctx.stroke();
    }
    for (let x = 24; x < 480; x += 36) {
      ctx.beginPath(); ctx.moveTo(x, 38); ctx.lineTo(x, 168); ctx.stroke();
    }

    // Doorway on left
    ctx.fillStyle = "#C88E55";
    rr(ctx, 14, 46, 54, 124, 4);
    ctx.fill();
    ctx.fillStyle = "#CBEBFF";
    rr(ctx, 20, 52, 42, 116, 2);
    ctx.fill();
    ctx.fillStyle = "#90D26D";
    ctx.fillRect(20, 142, 42, 26);

    // Window on right
    ctx.fillStyle = "#D7A167";
    rr(ctx, 376, 48, 80, 62, 5);
    ctx.fill();
    ctx.fillStyle = "#D7F1FF";
    rr(ctx, 382, 54, 68, 50, 3);
    ctx.fill();
    ctx.strokeStyle = "#D7A167";
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(416, 54); ctx.lineTo(416, 104); ctx.moveTo(382, 79); ctx.lineTo(450, 79); ctx.stroke();

    // Ambient sun motes
    for (const d of dust) {
      const dy = Math.sin(liveT * d.s + d.x) * 3;
      ctx.fillStyle = "rgba(255,255,255,0.55)";
      ctx.beginPath();
      ctx.arc(d.x, d.y + dy, d.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Countertop
    ctx.fillStyle = "#E7BC8A";
    ctx.fillRect(0, 166, 480, 18);
    ctx.fillStyle = "#C98E56";
    ctx.fillRect(0, 184, 480, 86);
    ctx.fillStyle = "rgba(90,48,16,0.16)";
    ctx.fillRect(0, 184, 480, 4);
  }

  function drawCamper(ctx, x, y, walkPhase, sleepy, inspector) {
    ctx.save();
    ctx.translate(x, y + Math.abs(Math.sin(walkPhase)) * -3);
    // Body
    ctx.fillStyle = inspector ? "#2B6CB0" : (sleepy ? "#8A7E72" : "#E06D53");
    rr(ctx, -16, -24, 32, 36, 10);
    ctx.fill();
    // Head
    ctx.fillStyle = "#FAD2B4";
    ctx.beginPath();
    ctx.arc(0, -38, 15, 0, Math.PI * 2);
    ctx.fill();
    // Cap
    ctx.fillStyle = inspector ? "#1E4E8C" : (sleepy ? "#6B5F54" : "#2F855A");
    ctx.beginPath();
    ctx.arc(0, -42, 15, Math.PI, 0);
    ctx.fill();
    ctx.fillRect(-15, -44, 24, 4);
    // Eyes
    ctx.fillStyle = "#2D241E";
    if (sleepy) {
      ctx.fillRect(-7, -38, 5, 2);
      ctx.fillRect(2, -38, 5, 2);
    } else {
      ctx.beginPath();
      ctx.arc(-5, -38, 2, 0, Math.PI * 2);
      ctx.arc(5, -38, 2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  function drawLunchbox(ctx, x, y, openAmt, xray, stale) {
    ctx.save();
    ctx.translate(x, y);
    // Base
    if (xray) {
      ctx.fillStyle = "rgba(35, 160, 220, 0.25)";
      ctx.strokeStyle = "#22D3EE";
      ctx.lineWidth = 2;
    } else {
      ctx.fillStyle = "#1D8A99";
      ctx.strokeStyle = "#125E69";
      ctx.lineWidth = 2;
    }
    rr(ctx, -46, -22, 92, 44, 8);
    ctx.fill();
    ctx.stroke();

    if (xray) {
      // Stale sandwich inside
      ctx.fillStyle = stale ? "#9C9482" : "#F3C677";
      rr(ctx, -34, -12, 26, 22, 4);
      ctx.fill();
      // Missing upgrade dashed slots
      ctx.setLineDash([3, 2]);
      ctx.strokeStyle = "#F87171";
      rr(ctx, -2, -14, 18, 26, 3);
      ctx.stroke();
      rr(ctx, 20, -14, 18, 26, 3);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#EF4444";
      ctx.font = "bold 11px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("?", 7, 3);
      ctx.fillText("?", 29, 3);
    }

    // Lid
    const lidY = -22 - openAmt * 26;
    ctx.save();
    ctx.translate(0, lidY);
    ctx.fillStyle = xray ? "rgba(56, 189, 248, 0.35)" : "#F27059";
    ctx.strokeStyle = xray ? "#22D3EE" : "#B94632";
    ctx.lineWidth = 2;
    rr(ctx, -48, -10, 96, 14, 6);
    ctx.fill();
    ctx.stroke();
    // Handle
    ctx.strokeStyle = "#475569";
    ctx.lineWidth = 3;
    rr(ctx, -14, -17, 28, 7, 3);
    ctx.stroke();
    ctx.restore();

    if (!xray && openAmt < 0.2) {
      ctx.fillStyle = "#FCD34D";
      ctx.fillRect(-30, -24, 8, 7);
      ctx.fillRect(22, -24, 8, 7);
    }
    ctx.restore();
  }

  function drawThermos(ctx, x, y, s) {
    ctx.save();
    ctx.translate(x, y); ctx.scale(s, s);
    ctx.fillStyle = "#38BDF8";
    rr(ctx, -9, -18, 18, 32, 5);
    ctx.fill();
    ctx.fillStyle = "#0284C7";
    rr(ctx, -7, -23, 14, 7, 3);
    ctx.fill();
    ctx.fillStyle = "#FDE047";
    ctx.beginPath(); ctx.arc(0, -2, 4, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawGoldenTreat(ctx, x, y, s) {
    ctx.save();
    ctx.translate(x, y); ctx.scale(s, s);
    ctx.fillStyle = "#FBBF24";
    ctx.strokeStyle = "#B45309";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.ellipse(0, 0, 10, 13, 0, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#FEF3C7";
    ctx.beginPath(); ctx.ellipse(-3, -4, 3, 5, -0.3, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawSparks(ctx, x, y, p, color) {
    if (p <= 0 || p >= 1) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const r1 = 10 + p * 20;
      const r2 = r1 + 7;
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1);
      ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2);
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawPlate(ctx, x, y, title, p) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = "#E2E8F0";
    ctx.beginPath(); ctx.ellipse(0, 4, 58, 20, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = "#CBD5E1";
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.ellipse(0, 0, 56, 18, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    const s1 = engine.easeSpring(clamp(p * 2.2, 0, 1));
    const s2 = engine.easeSpring(clamp((p - 0.25) * 2.2, 0, 1));
    const s3 = engine.easeSpring(clamp((p - 0.5) * 2.2, 0, 1));
    if (s1 > 0) drawThermos(ctx, -26, -6, 0.72 * s1);
    if (s2 > 0) drawGoldenTreat(ctx, 0, -4, 0.8 * s2);
    if (s3 > 0) {
      ctx.save(); ctx.translate(26, -4); ctx.scale(s3, s3);
      ctx.fillStyle = "#94A3B8"; rr(ctx, -3, -12, 6, 20, 3); ctx.fill();
      ctx.beginPath(); ctx.ellipse(0, -14, 6, 8, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
    labelTag(ctx, title, 0, 26, "#334155", "#FFFFFF");
    ctx.restore();
  }

  return engine.mount(container, {
    duration,
    beats,
    meta,
    render(ctx, { t, liveT }) {
      drawKitchenBg(ctx, liveT);

      let cam = { x: 240, y: 135, zoom: 1 };
      if (t < 2.4) {
        const p = smooth(t / 1.2);
        cam = { x: lerp(155, 240, p), y: 135, zoom: lerp(1.12, 1.05, p) };
      } else if (t < 4.8) {
        const p = smooth((t - 2.4) / 2.0);
        cam = { x: 240, y: lerp(135, 130, p), zoom: lerp(1.05, 1.18, p) };
      } else if (t < 7.4) {
        const p = smooth((t - 4.8) / 2.2);
        cam = { x: lerp(190, 260, p), y: 135, zoom: 1.12 };
      } else if (t < 10.2) {
        const p = smooth((t - 7.4) / 1.1);
        cam = { x: lerp(260, 285, p), y: lerp(135, 140, p), zoom: lerp(1.12, 1.25, p) };
      } else if (t < 13.0) {
        const p = smooth((t - 10.2) / 2.4);
        cam = { x: lerp(215, 265, p), y: 132, zoom: 1.2 };
      } else if (t < 15.8) {
        cam = { x: 240, y: 135, zoom: 1.04 };
      } else if (t < 18.4) {
        const p = smooth((t - 15.8) / 1.6);
        cam = { x: 240, y: 136, zoom: lerp(1.04, 1.14, p) };
      } else {
        const p = smooth((t - 18.4) / 1.4);
        cam = { x: 240, y: 135, zoom: lerp(1.14, 1.0, p) };
      }

      engine.withCamera(ctx, cam, () => {
        // Beat 1: Loose Kitchen Chaos
        if (t < 2.4) {
          const p = clamp(t / 2.4, 0, 1);
          const cx = lerp(240, 120, smooth(p));
          drawCamper(ctx, cx, 166, liveT * 10, false, false);

          const wob = Math.sin(liveT * 11) * 0.22 + engine.boilOffset(liveT, 1, 0.05);
          ctx.save();
          ctx.translate(cx + 28, 128);
          ctx.rotate(wob);
          // Tray
          ctx.fillStyle = "#CBD5E1";
          rr(ctx, -30, 8, 60, 10, 4);
          ctx.fill();
          labelTag(ctx, "TRAY", 0, 13, "#475569", "#FFF");
          // Wrappers
          const fl = Math.sin(liveT * 15) * 4;
          ctx.fillStyle = "#F97316";
          rr(ctx, -22, -10 + fl, 24, 16, 3);
          ctx.fill();
          ctx.fillStyle = "#38BDF8";
          rr(ctx, 2, -14 - fl, 22, 18, 3);
          ctx.fill();
          labelTag(ctx, "WRAP", 0, -4, "#7C2D12", "#FFF");
          // Recipe Spinner
          ctx.save();
          ctx.translate(0, -32);
          ctx.rotate(liveT * 6);
          ctx.fillStyle = "#FACC15";
          ctx.beginPath(); ctx.arc(0, 0, 14, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = "#B45309"; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(-14, 0); ctx.lineTo(14, 0); ctx.moveTo(0, -14); ctx.lineTo(0, 14); ctx.stroke();
          ctx.restore();
          labelTag(ctx, "SPIN", 0, -52, "#854D0E", "#FFF");
          ctx.restore();
        }

        // Beat 2: Seal the Lunchbox
        else if (t < 4.8) {
          const p = clamp((t - 2.4) / 2.4, 0, 1);
          const drop = smooth(clamp(p / 0.5, 0, 1));
          const snap = clamp((p - 0.5) / 0.5, 0, 1);

          // Sealer frame
          ctx.fillStyle = "#475569";
          rr(ctx, 182, 54, 116, 14, 4);
          ctx.fill();
          ctx.fillStyle = "#64748B";
          ctx.fillRect(234, 68, 12, 26 + drop * 28);

          if (p < 0.55) {
            const slide = lerp(1, 0, drop);
            ctx.fillStyle = "#CBD5E1"; rr(ctx, 210 - slide * 40, 138, 60, 10, 4); ctx.fill();
            ctx.fillStyle = "#F97316"; rr(ctx, 218 + slide * 30, 122, 24, 14, 3); ctx.fill();
            ctx.fillStyle = "#FACC15"; ctx.beginPath(); ctx.arc(240, 114 - slide * 18, 10, 0, Math.PI * 2); ctx.fill();
          }
          drawLunchbox(ctx, 240, 152, 1 - drop, false, false);
          drawSparks(ctx, 240, 130, snap, "#FBBF24");
          if (snap > 0.2) labelTag(ctx, "SEALED", 240, 188, "#0F766E", "#FFF");
        }

        // Beat 3: The Countertop Shortcut
        else if (t < 7.4) {
          const p = clamp((t - 4.8) / 2.6, 0, 1);
          drawThermos(ctx, 124, 154, 1);
          drawGoldenTreat(ctx, 162, 160, 1);
          labelTag(ctx, "COUNTER", 142, 186, "#92400E", "#FFF");

          drawCamper(ctx, 205, 164, 0, true, false);
          // Clipboard & stamp
          ctx.fillStyle = "#F8FAFC";
          rr(ctx, 186, 120, 36, 44, 4);
          ctx.fill();
          const stampP = engine.easeSpring(clamp((p - 0.35) * 2.2, 0, 1));
          if (stampP > 0.1) {
            ctx.save();
            ctx.translate(204, 140);
            ctx.rotate(-0.18);
            ctx.scale(1.4 - 0.4 * stampP, 1.4 - 0.4 * stampP);
            labelTag(ctx, "READY", 0, 0, "#16A34A", "#FFF");
            ctx.restore();
          }

          drawLunchbox(ctx, 308, 152, 0, false, false);
          labelTag(ctx, "UNCHECKED", 308, 188, "#64748B", "#FFF");
        }

        // Beat 4: Stale Box Trap (X-ray)
        else if (t < 10.2) {
          const p = clamp((t - 7.4) / 2.8, 0, 1);
          drawThermos(ctx, 136, 156, 0.9);
          drawGoldenTreat(ctx, 170, 160, 0.9);
          drawLunchbox(ctx, 285, 150, 0, true, true);
          // X-ray scan line
          const scanX = lerp(236, 334, (liveT * 1.4) % 1);
          ctx.strokeStyle = "rgba(34, 211, 238, 0.8)";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(scanX, 118); ctx.lineTo(scanX, 178); ctx.stroke();
          if (p > 0.3) labelTag(ctx, "STALE!", 285, 108, "#DC2626", "#FFF");
        }

        // Beat 5: Inspect Inside the Box (22 slots)
        else if (t < 13.0) {
          const p = clamp((t - 10.2) / 2.8, 0, 1);
          drawCamper(ctx, 132, 162, 0, false, true);
          // Open inspection tray with 22 slots (11x2)
          ctx.fillStyle = "#1D8A99";
          rr(ctx, 172, 102, 184, 72, 8);
          ctx.fill();
          ctx.fillStyle = "#F1F5F9";
          rr(ctx, 178, 108, 172, 60, 5);
          ctx.fill();

          const checkedCount = Math.floor(clamp(p * 24, 0, 22));
          for (let i = 0; i < 22; i++) {
            const col = i % 11;
            const row = Math.floor(i / 11);
            const sx = 185 + col * 14.5;
            const sy = 116 + row * 24;
            const ok = i < checkedCount;
            ctx.fillStyle = ok ? "#22C55E" : "#CBD5E1";
            rr(ctx, sx, sy, 11, 18, 2);
            ctx.fill();
          }
          labelTag(ctx, `${checkedCount}/22 SLOTS`, 264, 186, "#1E40AF", "#FFF");
        }

        // Beat 6: Two Clean Plates
        else if (t < 15.8) {
          const p = clamp((t - 13.0) / 2.6, 0, 1);
          drawPlate(ctx, 152, 154, "PLATE A", p);
          drawPlate(ctx, 328, 154, "PLATE B", p);
          // Seed card in middle
          ctx.fillStyle = "#FEF08A";
          ctx.strokeStyle = "#CA8A04";
          ctx.lineWidth = 1.5;
          rr(ctx, 218, 72, 44, 34, 4);
          ctx.fill(); ctx.stroke();
          labelTag(ctx, "SEED", 240, 89, "#854D0E", "#FFF");
        }

        // Beat 7: Flat Paper Photocopies
        else if (t < 18.4) {
          const p = clamp((t - 15.8) / 2.6, 0, 1);
          const slide = smooth(clamp((p - 0.25) / 0.55, 0, 1));
          const ax = lerp(152, 236, slide);
          const bx = lerp(328, 244, slide);
          for (const [px, lbl] of [[ax, "COPY A"], [bx, "COPY B"]]) {
            ctx.fillStyle = "rgba(255,255,255,0.92)";
            ctx.strokeStyle = "#64748B";
            ctx.lineWidth = 1.5;
            rr(ctx, px - 42, 116, 84, 52, 3);
            ctx.fill(); ctx.stroke();
            ctx.fillStyle = "#38BDF8"; ctx.fillRect(px - 30, 128, 18, 8);
            ctx.fillStyle = "#FBBF24"; ctx.fillRect(px - 8, 128, 18, 8);
            ctx.fillStyle = "#94A3B8"; ctx.fillRect(px + 14, 128, 18, 8);
            labelTag(ctx, lbl, px, 156, "#334155", "#FFF");
          }
          if (slide > 0.85) {
            drawSparks(ctx, 240, 142, (p - 0.75) * 4, "#22C55E");
            labelTag(ctx, "100% MATCH", 240, 98, "#15803D", "#FFF");
          }
        }

        // Beat 8: Cleared for Camp
        else {
          const p = clamp((t - 18.4) / 2.8, 0, 1);
          const moveOut = smooth(clamp((p - 0.45) / 0.55, 0, 1));
          const bx = lerp(240, 96, moveOut);
          if (moveOut > 0.05) drawCamper(ctx, bx - 44, 164, liveT * 9, false, false);
          drawLunchbox(ctx, bx, 152, 0, false, false);
          const stampP = engine.easeSpring(clamp(p * 2.5, 0, 1));
          if (stampP > 0.1) {
            ctx.save();
            ctx.translate(bx, 146);
            ctx.scale(1.5 - 0.5 * stampP, 1.5 - 0.5 * stampP);
            labelTag(ctx, "PASS", 0, 0, "#16A34A", "#FFF");
            ctx.restore();
          }
          drawSparks(ctx, bx, 130, clamp(p * 2, 0, 1), "#4ADE80");
        }
      });

      engine.drawSafeHud(ctx, t, beats);
    }
  });
}
