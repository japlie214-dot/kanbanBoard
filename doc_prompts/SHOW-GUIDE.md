# SHOW Authoring Guide — Physical Cutaway Formula (Mute-First Storytelling)

Turn abstract code, rules, and data flows into **one living cutaway physical machine or cross-section diorama** inside `480×270` HiDPI Canvas 2D—like a top science/engineering Short where **physics and motion explain everything even on mute** and spoken narration is just a crisp companion.

## 1. Give Abstract Concepts Body & Motion (Ban Telemetry Cards)
Never draw rounded wireframe panels with file headers (`VM RUN A`, `MODULE X`, pill dashboards). Instead, **translate the concept's constraint into a physical cutaway world**:
- **Seed / Determinism → Shared Camshaft & Meshing Gears:** Unpinned gears spin out of phase and drop mismatched items; drop one brass coupling pin into the drive gear (`drawGear(..., { pinned: true })`) and both yards/clocks lock stride.
- **Thresholds & Guards → Counterweighted Scale Beam (`drawScaleBeam`) or Sluice Baffle:** A `30c` coin fails to tip the weighted lever and rolls back out; a `45c` coin tips the beam smoothly and opens the feed chute.
- **Rate Limits / Buffers / Pipelines → Cutaway Tank (`drawTank`) & Sluice Channel (`drawChannel`) or Printing Press:** Excess particles spill over an un-baffled lip; bolting on the weir/buffer fills a side chamber smoothly and feeds downstream steadily.
- **Mute-First Litmus Test:** If you mute audio AND hide all captions, the viewer must still see *why the first attempt broke* (slipping gear teeth, overflowing fluid, tilted beam bouncing light coin) and *how the added physical part fixed it*. Keep `>= 26px` clearance between stacked parts (`drawScaleBeam`, `drawPadlock`, `drawTank`, `drawBadge`) and draw coins slightly above scale pans so nothing overlaps.

## 2. Continuous Ambient Motion + Beat Storyboard
Use **`t`** for beat progression and **`liveT`** for ambient cycles (rotating gears, sloshing tank waves, drifting steam/rain drops, conveyor pulses) so the scene stays alive smoothly even when Narrate holds a beat boundary waiting for audio to finish.
Before writing `show_js`, author `"storyboard"` using the **Constraint-Chain** (`Naive Start -> BUT -> SO -> Name -> Stress Test -> Reveal`) grounded in `constraint_evidence`:
- `physical_analogy`: The exact physical cutaway machine embodying this concept.
- `zoom_target`: Subtle focal pan (`zoom <= 1.28` in `withCamera` so nothing clips off-canvas).
- `beats` (`4` beats, `~4.5–5.5s` each inside `18–20s`):
  - `label` (`<= 22` chars), `start`, `end`
  - `but` (`<= 56` chars): physical failure shown on screen
  - `so` (`<= 56` chars): exact physical fix added to the machine
  - `term` (`<= 28` chars): technical symbol revealed *after* the visual click
  - `narration`: **8–12 words max** — crisp companion line synced cleanly with beat timing. Keep visual stage labels minimal (`1–2` word diegetic tags like `45c`, `3x`, `#weather`).

## 3. Exact `CinemaEngine` API Contract (`render(ctx, { t, liveT })`)
Export `export function mountShow(container, engine, meta)` returning `engine.mount(container, { duration, beats, meta, render(ctx, { t, liveT }) { ... } })`. Keep main props inside **`x ∈ [34..446]`, `y ∈ [38..224]`**; call `engine.drawBackdrop(ctx)` first and `engine.drawSafeHud(ctx, t, beats)` + `engine.drawVignette(ctx)` last.
- **Curves & Math (Zero `Math.random()` / `Date.now()`):**
  - `engine.easeSpring(progress01)`, `engine.springMove(t, t0, fromVal, toVal, 'snappy'|'smooth')`, `engine.lerp(a, b, u)`, `engine.smoothstep(e0, e1, t)`, `engine.clamp(v, lo, hi)`, `engine.stagger(t, idx, stepSec, delaySec)`, `engine.breathe(t, amp, freq)` → `number`, `engine.boilOffset(t, seed, amp)` → **`number` (scalar, never `.x`/`.y`)**, `engine.createRNG(seed)`.
- **Mechanical & Cutaway Helpers + full HTML5 Canvas 2D (`ctx`):**
  - `engine.drawGear(ctx, cx, cy, r, angleRad, { teeth, stroke, fill, pinned, pinColor, alpha })`
  - `engine.drawScaleBeam(ctx, cx, cy, halfW, tiltRad, { stroke, beamColor, alpha })`
  - `engine.drawTank(ctx, x, y, w, h, fillRatio01, { liquidColor, waveT: liveT, stroke, alpha })`
  - `engine.drawChannel(ctx, [[x1,y1],[x2,y2],...], { width, pulse, flowColor, dropColor, drops })`
  - `engine.drawCurvedArrow(ctx, x1, y1, x2, y2, { color, curve, pulse, alpha })`
  - `engine.drawCoin(ctx, cx, cy, r, { label, fill, stroke, alpha })`, `engine.drawPadlock(ctx, cx, cy, locked, { scale })`, `engine.drawDial(ctx, cx, cy, r, angleRad, opts)`, `engine.drawSparks(ctx, cx, cy, progress01, colorStr, seed)`, `engine.drawBadge(ctx, cx, cy, text, opts)`
  - Plus any custom `ctx.beginPath()`, `bezierCurveTo`, `arc`, radial gradients, coops, hens, eggs, pistons, valves, belts, or levers you illustrate!

Put deeper engineering trade-offs in `"show_companion_html"` underneath the canvas.
