# SHOW Authoring Guide (480x270 Constraint-Chain Explainer + Narration)

Turn the subsection's `tell_html` and `constraint_evidence` into a visual explanation so clear someone understands *why this design had to exist* in 18 seconds—without jargon first.

## 1. The Constraint-Chain Method (Mandatory `storyboard` Above `show_js`)
Include `"storyboard": { "physical_analogy": "...", "zoom_target": "...", "beats": [...] }` before writing `show_js`, following this 6-step causal story instead of an unmotivated feature tour:
1. **Start Naive (First 3–4s):** Begin with the simplest solution anyone would try first. Show why it looks fine at first glance.
2. **Introduce the Constraint (`BUT`):** Let real data or an edge case from `constraint_evidence` (`cases`, `tickets`, `epic`) break that naive approach **before** mentioning the fix.
3. **Follow the Mechanism (`SO`):** Upgrade *only the exact part that failed* so the viewer watches the persistent hero object get rescued. Keep inactive context dimmed (~38% alpha).
4. **Name After Seeing:** Only reveal the real module, term, or mechanism name (`beat.term` / `beat.caption`) *after* the shape/motion already explained it.
5. **Stress-Test (Beat 3):** Hit the mechanism with one sharp boundary or failure case (rejected wrong shape, fallback path, non-mutating guard) to prove *why* this constraint-driven design holds.
6. **Earned Reveal (Beat 4):** Pull back to the simplified end state (`beat.reveal` or earned invariant) that earns its simplicity.

## 2. Clean-Room CinemaEngine v2.1 Requirements
- Export `export function mountShow(container, engine, meta) { return engine.mount(container, { duration, beats, meta, render(ctx, { t }) { ... } }); }`.
- Always pass `meta` cleanly into `engine.mount(...)` so the audio narration toggle can resolve `/api/doc/audio?project=...&slug=...`.
- Each beat in `beats` SHOULD include:
  - `label`: short Beat title (`<= 28` chars)
  - `start` / `end`: seconds inside `duration` (e.g., 16s or 18s across 4 beats)
  - `but`: short tension clause shown in the first half of the beat (`<= 58` chars)
  - `so`: short resolution clause shown in the second half (`<= 58` chars)
  - `term`: real code/architecture term revealed *after* the visual click (`<= 34` chars)
  - `caption`: fallback single-line takeaway if `but`/`so` omitted (`<= 68` chars)
  - `narration`: 1 spoken sentence (`<= 24` words) for Pocket TTS / Web Speech synthesis!
- Use deterministic pure-`t` helpers: `engine.springMove`, `engine.stagger`, `engine.breathe`, `engine.createRNG`, `engine.boilOffset`, `engine.withCamera`, and physical primitives (`drawBackdrop`, `drawCapsule`, `drawSocket`, `drawKeyPiece`, `drawPipe`, `drawBrassTag`, `drawSparks`, `drawVignette`). Zero `Math.random()`, zero `Date.now()`, zero inline `style=`.
- **Always delegate HUD & two-phase captions to `engine.drawSafeHud(ctx, t, beats, THEME)`** at the end of `render`.

## 3. Minimal Reference Pattern
```js
export function mountShow(container, engine, meta) {
  const beats = [
    { label: "1. Naive Trust", start: 0, end: 4.5, but: "Square token claims done without proof", so: "Constraint gate checks shape before commit", term: "Gate 2 · Diff Socket", narration: "A naive checkmark fails until a shaped proof socket locks out unverified claims." },
    { label: "2. Star Key Seal", start: 4.5, end: 9, but: "Self-approval stamps match any lock", so: "Independent star-key seals the envelope", term: "kb-qa Audit", narration: "An independent auditor key clicks into the star socket and seals the envelope." },
    { label: "3. Side Rail Tag", start: 9, end: 13.5, but: "Appending edits would crack the seal", so: "External brass tag clips onto side rail", term: "Sidecar Case", narration: "Sidecar evidence clips onto an external brass rail without breaking the original seal." },
    { label: "4. Shipped Crate", start: 13.5, end: 18, but: "Loose builds ship stale bundles", so: "Verified seal + rail arrive intact", term: "Release Invariant", narration: "Every crate reaches release with both its certification seal and audit rail intact." }
  ];
  return engine.mount(container, {
    duration: 18,
    beats,
    meta,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);
      const zoom = engine.lerp(1, 1.9, engine.smoothstep(4.5, 5.7, t) * (1 - engine.smoothstep(9, 10.2, t)));
      engine.withCamera(ctx, { x: 240, y: 138, zoom }, () => {
        engine.drawCapsule(ctx, 184, 104, 112, 68, { label: "T042" });
        engine.drawSocket(ctx, 240, 140, "star", { stroke: t > 6.5 ? "#10B981" : "#94A3B8" });
      });
      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    },
  });
}
```
