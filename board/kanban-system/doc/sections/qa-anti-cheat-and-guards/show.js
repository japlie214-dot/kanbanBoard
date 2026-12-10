export function mountShow(container, engine, meta) {
  const beats = [
    { label: "1. Bypass Rejected", start: 0, end: 4, caption: "Direct kanban_move bounces off DONE; guard blocks key snooping" },
    { label: "2. Single-Use Key",  start: 4, end: 8, caption: "Isolated kb-qa slots the 144-bit OTP key to seal ticket DONE" },
    { label: "3. Burn & Rotate",   start: 8, end: 12, caption: "Used key burns immediately; replayed OTP bounces off rotated teeth" },
    { label: "4. Fast Guard Lock", start: 12, end: 16, caption: "Zero-lag python -S guard and rotating OTP keep DONE tamper-proof" }
  ];

  const rng = engine.createRNG(530);
  const keyBits = Array.from({ length: 8 }, (_, i) => (rng() > 0.45 ? 1 : 0));
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  return engine.mount(container, {
    duration: 16,
    scrubberLabel: "QA Anti-Cheat & Guard",
    beats,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);

      const zoomIn = engine.smoothstep(4.0, 5.1, t);
      const zoomOut = engine.smoothstep(11.8, 13.0, t);
      const zoom = engine.lerp(1, 1.82, zoomIn * (1 - zoomOut));
      const camX = engine.lerp(240, 286, zoomIn * (1 - zoomOut));
      const camY = engine.lerp(135, 138, zoomIn * (1 - zoomOut));

      const dimContext = zoomIn * (1 - zoomOut);
      const inactiveAlpha = engine.lerp(1, 0.38, dimContext);
      const pulse = engine.breathe(t, 2.5);
      const boil = engine.boilOffset(t, 7);
      const bx = boil && typeof boil.x === "number" ? boil.x * 0.4 : 0;
      const by = boil && typeof boil.y === "number" ? boil.y * 0.4 : 0;

      engine.withCamera(ctx, { x: camX, y: camY, zoom }, () => {
        // Pneumatic OTP pipe from Key Safe to kb-qa bay
        engine.drawPipe(ctx, 128, 86, 206, 120, {
          stroke: t >= 4.2 && t < 8 ? "#F59E0B" : "#475569",
          lineWidth: 3
        });
        // Rail from ticket start to DONE vault
        engine.drawPipe(ctx, 72, 168, 356, 168, {
          stroke: "#334155",
          lineWidth: 2
        });

        // Top-left: .qa_passkey & kb-qa.md glass safe + python -S guard shutter
        ctx.save();
        ctx.globalAlpha = t < 4 ? 1 : inactiveAlpha;
        engine.drawCapsule(ctx, 44, 58, 92, 54, {
          label: ".qa_passkey",
          stroke: "#38BDF8",
          fill: "rgba(15, 23, 42, 0.85)"
        });
        engine.drawBrassTag(ctx, 90, 50, "kb-qa.md", { fill: "#1E293B", stroke: "#64748B" });

        // Guard shutter slams down in Beat 1 and stays armed in Beat 4
        const shutterClose = t < 4
          ? engine.smoothstep(1.8, 2.25, t) * (1 - engine.smoothstep(3.6, 4.0, t))
          : engine.smoothstep(12.2, 13.0, t);
        if (shutterClose > 0.02) {
          ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
          ctx.strokeStyle = "#38BDF8";
          ctx.lineWidth = 1.5;
          const shH = 54 * shutterClose;
          ctx.fillRect(44, 58, 92, shH);
          ctx.strokeRect(44, 58, 92, shH);
          engine.drawBrassTag(ctx, 90, 118, "python -S guard", { fill: "#0F172A", stroke: "#38BDF8" });
        }

        // Unauthorized snooping probe in Beat 1
        if (t < 4.0) {
          const probeIn = engine.smoothstep(1.1, 1.9, t);
          const probeBounce = engine.smoothstep(2.0, 2.7, t);
          const px = engine.lerp(18, 42, probeIn) - probeBounce * 20;
          ctx.strokeStyle = "#EF4444";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(14, 85);
          ctx.lineTo(px, 85);
          ctx.stroke();
          if (t >= 1.95 && t <= 2.9) {
            engine.drawSparks(ctx, 44, 85, clamp((t - 1.95) / 0.95, 0, 1), { color: "#38BDF8" });
          }
        }
        ctx.restore();

        // Center: Isolated kb-qa courier chamber
        ctx.save();
        ctx.strokeStyle = t >= 4 && t < 12 ? "#10B981" : "#475569";
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 3]);
        ctx.strokeRect(184, 96, 98, 94);
        ctx.setLineDash([]);
        engine.drawBrassTag(ctx, 233, 90, "kb-qa (isolated)", {
          fill: "#0F172A",
          stroke: t >= 4 && t < 12 ? "#10B981" : "#64748B"
        });
        ctx.restore();

        // Right: Armored DONE Vault & kanban_qa star socket
        const vaultSealed = t >= 6.4 && t < 8.4;
        const rotated = t >= 9.6;
        engine.drawCapsule(ctx, 314, 92, 116, 102, {
          label: "DONE VAULT",
          stroke: vaultSealed ? "#10B981" : rotated ? "#38BDF8" : "#94A3B8",
          fill: "rgba(15, 23, 42, 0.92)"
        });
        engine.drawBrassTag(ctx, 372, 84, "kanban_qa", { fill: "#1E293B", stroke: "#F59E0B" });

        // Rotating 144-bit tumbler dial inside vault
        const dialAngle = engine.smoothstep(9.1, 10.0, t) * (Math.PI / 3);
        ctx.save();
        ctx.translate(396, 124);
        ctx.rotate(dialAngle);
        ctx.strokeStyle = rotated ? "#38BDF8" : "#F59E0B";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(0, 0, 14, 0, Math.PI * 2);
        ctx.stroke();
        for (let i = 0; i < keyBits.length; i++) {
          const a = (i / keyBits.length) * Math.PI * 2;
          const r1 = 9;
          const r2 = keyBits[i] ? 14 : 11;
          ctx.beginPath();
          ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1);
          ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2);
          ctx.stroke();
        }
        ctx.restore();

        // Star certification socket on the vault face
        engine.drawSocket(ctx, 336, 142, "star", {
          stroke: vaultSealed ? "#10B981" : rotated ? "#38BDF8" : "#F59E0B",
          scale: 1 + (vaultSealed ? 0.05 * pulse : 0)
        });

        // Persistent hero ticket capsule T009
        let heroX = 76;
        let heroY = 152;
        if (t < 4) {
          const push = engine.smoothstep(0.4, 1.75, t);
          const bounce = engine.smoothstep(1.8, 2.7, t);
          heroX = engine.lerp(66, 266, push) - bounce * 180;
        } else if (t < 8) {
          const enter = engine.smoothstep(5.6, 6.9, t);
          heroX = engine.lerp(86, 338, enter);
        } else {
          heroX = 338;
        }
        engine.drawCapsule(ctx, heroX + bx * 0.2, heroY + by * 0.2, 62, 32, {
          label: t >= 6.6 ? "T009 DONE" : "T009",
          stroke: t >= 6.6 ? "#10B981" : "#E2E8F0",
          fill: t >= 6.6 ? "rgba(16, 185, 129, 0.18)" : "rgba(30, 41, 59, 0.9)"
        });

        // Beat 1: Direct kanban_move square stamp bounces off star socket
        if (t < 4.2) {
          ctx.save();
          ctx.globalAlpha = t < 3.6 ? 1 : 1 - engine.smoothstep(3.6, 4.2, t);
          const lunge = engine.smoothstep(0.4, 1.75, t);
          const recoil = engine.smoothstep(1.8, 2.7, t);
          const sx = engine.lerp(136, 314, lunge) - recoil * 150;
          engine.drawKeyPiece(ctx, sx, 142, "square", { stroke: "#EF4444", fill: "rgba(239, 68, 68, 0.2)" });
          engine.drawBrassTag(ctx, sx, 122, "kanban_move", { fill: "#450A0A", stroke: "#EF4444" });
          if (t >= 1.75 && t <= 2.75) {
            engine.drawSparks(ctx, 324, 142, clamp((t - 1.75) / 1.0, 0, 1), { color: "#EF4444" });
          }
          ctx.restore();
        }

        // Beat 2 & 3: Single-use 144-bit star-key travels through pipe, locks, then burns
        if (t >= 4.1 && t < 11.8) {
          const pipeMove = engine.smoothstep(4.2, 5.4, t);
          const slotMove = engine.smoothstep(5.5, 6.4, t);
          let kx = engine.lerp(116, 224, pipeMove);
          let ky = engine.lerp(86, 134, pipeMove);
          if (t >= 5.5) {
            kx = engine.lerp(224, 336, slotMove);
            ky = engine.lerp(134, 142, slotMove);
          }

          // Replay attempt in Beat 3 after key burned & tumbler rotated
          if (t >= 9.9) {
            const replayIn = engine.smoothstep(10.0, 10.7, t);
            const replayBack = engine.smoothstep(10.75, 11.4, t);
            const rx = engine.lerp(246, 326, replayIn) - replayBack * 72;
            engine.drawKeyPiece(ctx, rx, 142, "star", { stroke: "#EF4444", fill: "rgba(127, 29, 29, 0.35)" });
            engine.drawBrassTag(ctx, rx, 122, "replayed OTP", { fill: "#450A0A", stroke: "#EF4444" });
            if (t >= 10.7 && t <= 11.6) {
              engine.drawSparks(ctx, 330, 142, clamp((t - 10.7) / 0.9, 0, 1), { color: "#EF4444" });
            }
          } else {
            const burning = t >= 8.3;
            engine.drawKeyPiece(ctx, kx, ky, "star", {
              stroke: burning ? "#F97316" : "#F59E0B",
              fill: burning ? "rgba(249, 115, 22, 0.3)" : "rgba(245, 158, 11, 0.25)"
            });
            engine.drawBrassTag(ctx, kx, ky - 20, burning ? "OTP burned" : "144-bit OTP", {
              fill: "#1E293B",
              stroke: burning ? "#F97316" : "#F59E0B"
            });
            if (burning && t <= 9.5) {
              engine.drawSparks(ctx, 336, 142, clamp((t - 8.3) / 1.2, 0, 1), { color: "#F97316" });
            }
          }
        }

        // Beat 4: Fresh rotated OTP key staged in kb-qa bay
        if (t >= 12.2) {
          const readyAlpha = engine.smoothstep(12.2, 13.0, t);
          ctx.save();
          ctx.globalAlpha = readyAlpha;
          engine.drawKeyPiece(ctx, 233, 138, "star", { stroke: "#38BDF8", fill: "rgba(56, 189, 248, 0.2)" });
          engine.drawBrassTag(ctx, 233, 162, "fresh OTP", { fill: "#0F172A", stroke: "#38BDF8" });
          ctx.restore();
        }
      });

      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    }
  });
}
