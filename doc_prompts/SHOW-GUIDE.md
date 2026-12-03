# SHOW Authoring Guide — Constraint-Chain Re-Invention (480x270 Cinema)

Turn the subsection's `tell_html` and `constraint_evidence` (linked Cases, pre-empted `Constraint:` notes, Pluto negative tests, TELL ADR-lite decisions, tickets, `epic.md`) into an intuitive, additive visual explanation—so someone with zero prior knowledge *re-invents* the feature piece by piece.

## 1. Storyboard First (Required JSON Field Above `show_js`)

Before writing `show_js`, include a `"storyboard"` object in your JSON output using the **Constraint-Chain (`Naive Start -> But -> So -> Name -> Stress Test -> Reveal`)** formula:

- **`physical_analogy` (required):** Translate the software mechanism into a concrete physical-world object whose **shape and physics carry the meaning** (e.g., lock-and-key sockets, sealed glass dome + external brass rail, single-file chute, pressure valve, sorting gate). Keep filenames as tiny secondary tags—never draw labeled rectangles sliding around as the primary visual.
- **`zoom_target` (optional / complimentary):** Name a world point `{x, y}` to zoom into via `engine.withCamera` when a close-up clarifies a hidden seam or rule.
- **`beats` (4–5 cumulative beats on ONE persistent structure):**
  1. **`naive_start`:** Simplest 1-object baseline in second person, zero jargon (*"If you have X and do Y, you have Z"*).
  2. **2–3 Additive Rungs (`but` → `so` → `term`):** Pull real constraints from `constraint_evidence` in strict priority order (never stall when `cases` is empty—clean QA passes still leave pre-empted guardrails!):
     - **Tier 1 (`cases`):** Real QA rejections & Boss discovery bugs in `board/_cases/`.
     - **Tier 2 (`preempted_constraints`):** Agent's 1-line `Constraint:` / `Avoided:` notes from clean-pass tickets.
     - **Tier 3 (`pluto_tests`):** Pluto negative & boundary tests—every negative test IS a pre-empted bug. Invert `"test rejects X"` directly into `BUT: X breaks the naive setup` → `SO: add the physical safeguard`.
     - **Tier 4 (`tell_decisions`):** The `Why Built This Way` (ADR-lite) bullets already written in `tell_html`.
     - **Tier 5 (fallback):** Only if all 4 tiers are empty, derive the exact failure mode that each safeguard in `tell_html` prevents.
     - `but`: short tension line (`<= 58` chars) showing what breaks right now.
     - `so`: short physical modification (`<= 58` chars) bolted onto the **exact same persistent structure** (never wipe the canvas).
     - `term`: the real technical name revealed *only after* the visual fix lands.
     - `narration`: crisp spoken line (`<= 3.5` words/sec, rhythmic Short-style cadence) used for optional Pocket TTS / speech narration.
  3. **`stress_test` + `reveal`:** Run one concrete scenario through the completed structure and land the identity reveal: `"Congratulations — you've built <Feature Name>."`

## 2. Clean-Room CinemaEngine v2.1 Craft

- Export `export function mountShow(container, engine, meta) { ... return stage; }` targeting `engine.mount(container, { duration, beats, meta, render })`.
- Keep `render(ctx, state)` a pure function of `state.t`: use `engine.springMove`, `engine.stagger`, `engine.breathe`, `engine.createRNG`, `engine.boilOffset`, `engine.withCamera`, and physical primitives (`drawBackdrop`, `drawCapsule`, `drawSocket`, `drawKeyPiece`, `drawPipe`, `drawBrassTag`, `drawSparks`, `drawVignette`). Zero `Math.random()` or `Date.now()`.
- **Always call `engine.drawSafeHud(ctx, state.t, beats, THEME)`** at the end of `render` so the two-phase **`BUT` -> `SO + TERM`** caption pocket renders cleanly with zero overlap and zero clipping.
- Put the **hidden second-order bonus / architectural trade-off** in `show_companion_html` underneath the canvas—never repeating the `BUT / SO` captions.
