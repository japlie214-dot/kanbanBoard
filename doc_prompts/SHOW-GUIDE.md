# SHOW Authoring Guide (480x270 Physical-Mechanism Explainer)

Turn the subsection's `tell_html` into a visual explanation so intuitive that someone with zero prior knowledge understands the mechanism on mute—like a biology channel showing a virus spike locking into a shaped cell receptor.

## 1. Storyboard First (Required JSON Field Above `show_js`)

Before writing `show_js`, include a `"storyboard"` object in your JSON output:
- **`physical_analogy` (required):** Translate the software mechanism into a concrete physical-world mechanism whose **shape and physics carry the meaning** (e.g., lock-and-key sockets, sealed glass dome + external brass rail, sorting gate, pressure valve, conveyor). Keep filenames as tiny secondary tags—never draw labeled rectangles sliding around as the primary visual.
- **`zoom_target` (optional / complimentary):** If a close-up clarifies a hidden seam or rule (like zooming into a receptor notch), name the world point to zoom into via `engine.withCamera`.
- **`beats` (4 causal beats chained by "because of that", not "and then"):**
  1. **Concrete Tension (`setup`):** One real input/failure showing what breaks or stalls without this mechanism.
  2. **Mechanism in Motion (`turn`):** Follow that **exact same persistent hero object** as the mechanism transforms or routes it while inactive context dims to ~38% opacity.
  3. **Boundary / Proof (`proof`):** Hit the mechanism with one sharp edge case (rejected invalid shape, offline fallback, or non-mutating guard) to prove *why* it works this way.
  4. **Earned Payoff (`payoff`):** Pull back to the resulting state with one concrete invariant earned by the story.

## 2. Clean-Room CinemaEngine v2 Craft

- Export `export function mountShow(container, engine, meta) { ... return stage; }` targeting `engine.mount(container, { duration, beats, render })`.
- Keep `render(ctx, state)` a pure function of `state.t`: use `engine.springMove`, `engine.stagger`, `engine.breathe`, `engine.createRNG`, `engine.boilOffset`, `engine.withCamera`, and physical primitives (`drawBackdrop`, `drawCapsule`, `drawSocket`, `drawKeyPiece`, `drawPipe`, `drawBrassTag`, `drawSparks`, `drawVignette`). Zero `Math.random()` or `Date.now()`.
- **Always delegate HUD & captions to `engine.drawSafeHud(ctx, state.t, beats, THEME)`** at the end of `render` so beat pills never collide and captions (`<= 68` chars) never clip off the right edge.

## 3. Minimal Reference Pattern

```js
export function mountShow(container, engine) {
  const beats = [
    { label: "1. Shape Mismatch", start: 0, end: 4, caption: "Square stamp bounces off the star certification socket" },
    { label: "2. Star Key Seal",  start: 4, end: 8, caption: "Independent star-key clicks in and seals the envelope" },
    { label: "3. Side Rail Tag",  start: 8, end: 12, caption: "External brass tag clips on without breaking the seal" },
    { label: "4. Shipped Crate",  start: 12, end: 16, caption: "Every original seal stays intact across the release" },
  ];
  return engine.mount(container, {
    duration: 16,
    beats,
    render(ctx, { t }) {
      engine.drawBackdrop(ctx);
      const zoom = engine.lerp(1, 2.0, engine.smoothstep(4, 5.2, t) * (1 - engine.smoothstep(8, 9.2, t)));
      engine.withCamera(ctx, { x: 240, y: 138, zoom }, () => {
        engine.drawCapsule(ctx, 184, 104, 112, 68, { label: "T042" });
        engine.drawSocket(ctx, 240, 140, "star", { stroke: t > 5.5 ? "#10B981" : "#94A3B8" });
      });
      engine.drawSafeHud(ctx, t, beats);
      engine.drawVignette(ctx);
    },
  });
}
```
