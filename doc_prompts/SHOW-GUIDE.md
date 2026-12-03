# SHOW Authoring Guide — Constraint-Chain Storytelling with Custom Canvas 2D

Turn the subsection's `tell_html` and `constraint_evidence` (linked Cases, pre-empted `Constraint:` notes, Pluto negative tests, TELL ADR-lite decisions, tickets, `epic.md`) into an intuitive visual explanation anyone can grasp in 16–20 seconds.

## 1. Draw the Real Subject — Not Wireframe Boxes
You have **full HTML5 Canvas 2D (`ctx`) creative freedom** inside a crisp `480×270` logical 16:9 viewport rendered at 2× HiDPI:
- **Illustrate domain props directly** with `ctx.beginPath()`, `arc`, `bezierCurveTo`, rounded panels, gradients, arrows, dials, meters, coins, locks, rain/sun clouds, coops/barns, glowing golden eggs, conveyors, etc.
- **Do NOT force unrelated mechanisms into generic grey `drawCapsule` + star-socket rectangles.** Treat boxes & pipes as a last resort; use crisp custom vector shapes and motion so the domain reads visually even without labels.
- Keep all primary visuals inside the safe inner stage **`x ∈ [34..446]`, `y ∈ [38..224]`** so top beat badges (`y <= 28`) and bottom `BUT / SO` captions (`y >= 240`) never collide with your art.

## 2. Storyboard First (`"storyboard"` Required Above `"show_js"`)
Use the **Constraint-Chain (`Naive Start -> But -> So -> Name -> Stress Test -> Reveal`)** method across 4–5 cumulative beats on one persistent world:
- **`physical_analogy` (required):** Concrete physical-world mechanism or metaphor fitted directly to THIS subsystem.
- **`zoom_target` (optional):** Subtle close-up focal point (`zoom <= 1.32` in `withCamera` so outer props don't slice off-screen).
- **`beats` (`4–5` objects):** Pull constraints in strict priority from `constraint_evidence`: **Tier 1 (`cases`) → Tier 2 (`preempted_constraints`) → Tier 3 (`pluto_tests`) → Tier 4 (`tell_decisions`) → Tier 5 (`tickets`/`epic`)**. Each beat has:
  - `label` (`<= 22` chars), `start` / `end` (seconds)
  - `but` (`<= 58` chars): what breaks in the naive setup
  - `so` (`<= 58` chars): the targeted safeguard modifying the persistent scene
  - `term` (`<= 30` chars): technical symbol/name revealed *after* the visual click
  - `narration`: 1 spoken sentence (`<= 24` words) for TTS / speech synthesis

## 3. Exact `CinemaEngine` API Contract (Zero Guessing)
Always export `export function mountShow(container, engine, meta)` returning `engine.mount(container, { duration, beats, meta, render(ctx, { t }) { ... } })`:
- **Time & Springs (pure functions of `t`, zero `Math.random()` / `Date.now()`):**
  - `engine.easeSpring(progress)` → `0..1` overshoot spring for normalized `progress` in `[0, 1]`.
  - `engine.springMove(t, t0, fromVal, toVal, 'snappy'|'smooth'|'heavy')` → animates `fromVal → toVal` starting at `t0`.
  - `engine.lerp(a, b, u)`, `engine.smoothstep(e0, e1, t)`, `engine.clamp(v, lo, hi)`, `engine.stagger(t, idx, stepSec, delaySec)`.
  - `engine.breathe(t, amp, freq)` → `number`; `engine.boilOffset(t, seed, amp)` → **`number` (scalar — NEVER access `.x` or `.y`!)**.
  - `engine.createRNG(seed)` → `() => number`.
- **Camera & HUD:**
  - `engine.withCamera(ctx, { x, y, zoom }, () => { ... })` *(keep `zoom` in `[1.0, 1.32]`)*.
  - `engine.drawBackdrop(ctx, theme?)` at frame start; `engine.drawSafeHud(ctx, t, beats, theme?)` + `engine.drawVignette(ctx)` at frame end.
- **Optional Vector Helpers (all coordinates in `480×270`):**
  - `engine.drawCurvedArrow(ctx, x1, y1, x2, y2, { color, curve, pulse, alpha })`
  - `engine.drawBadge(ctx, cx, cy, text, { fill, stroke, fg, alpha })` *(center-anchored, auto-sized)*
  - `engine.drawCoin(ctx, cx, cy, r, { fill, stroke, label, alpha })`, `engine.drawPadlock(ctx, cx, cy, locked, { scale })`, `engine.drawDial(ctx, cx, cy, r, angleRad, { stroke, needle })`, `engine.drawSparks(ctx, cx, cy, progress01, colorStr, seed)`
  - Legacy helpers if ever needed: `drawCapsule(ctx, x, y, w, h, opts)`, `drawSocket(ctx, cx, cy, shape, opts)`, `drawKeyPiece(ctx, cx, cy, shape, opts)`, `drawPipe(ctx, x1, y1, x2, y2, opts)`, `drawBrassTag(ctx, cx, cy, text, { fill, stroke, align: 'center', alpha })`.

Put any deeper trade-off note in `"show_companion_html"` beneath the canvas.
