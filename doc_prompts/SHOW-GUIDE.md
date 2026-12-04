# SHOW Authoring Guide (`480×270`, `DPR=2`, full HTML5 Canvas 2D)

Deliver a self-contained animated short (`Fc7z8feQUWU` / `uwluyQowEdE` clarity) so a bright 10-year-old understands why a software design exists without reading code first.

## Destination (What the Viewer Sees and Hears)
- **One everyday world:** Every beat unfolds inside a single cohesive real-world scene (kitchen counter, shop door, pond, workbench) whose physical cause-and-effect mirrors the software problem, why a naive shortcut leaks, and why the real safeguard works.
- **Readable prop pairing:** Key physical objects on stage keep a concise paired label linking them to their `cast` software concept (`"Lunchbox · farm.html"`, `"Press · build.mjs"`), spaced cleanly without touching neighboring labels or props.
- **Synced `"that's ..."` spotlight:** Spoken `narration` uses natural everyday phrasing and bridges key reveals with clear `"that's <short concept>"` lines (*"The Sealer locks all three inside—that's `build.mjs`."*). Whenever a beat's `narration` lands a `"that's ..."` or `"those are ..."` reveal, highlight the actual target object(s) directly (using separate branched pointers onto each matching prop for plurals) with a single crisp `"that's <short concept>"` callout pointing straight at it.
- **Kinetic story beats (`~1.5–3s` each):** Open directly inside the stakes, animate continuous physical action (`t` + `liveT`) and smooth `withCamera` tracking, and pair each visual beat with a tight `~8–14`-word `narration` line.

## Runtime Contract (`CinemaEngine`)
Export `export function mountShow(container, engine, meta)` returning `engine.mount(container, { duration, beats, meta, render(ctx, { t, liveT }) { ... } })`.
- **Clocks & HUD:** `t` (`0..duration`) drives story progression and pauses gently at beat ends while `Narrate` finishes speaking; `liveT` runs continuously for subtle ambient motion. Pass beats verbatim and call `engine.drawSafeHud(ctx, t, beats)` for beat titles and bottom captions (`[24..456, 36..224]` safe stage zone).
- **Camera & framing:** Paint full-bleed `480×270` sky/ground backdrops outside `engine.withCamera(ctx, { x, y, zoom }, fn)`. World `(x, y)` maps to canvas center `(240, 135)`, making `{ x: 240, y: 135, zoom: 1 }` neutral (`zoom <= 1.28`).
- **Safe JS helpers:** `engine.boilOffset(t, seed, amp)` returns a **scalar** `number`; `engine.easeSpring(progress01)` takes `[0..1]`; use `engine.createRNG(seed)` (`zero Math.random()`, `Date.now()`, `inline style=`, `alert()`). Put API definitions and code specifics in `"show_companion_html"`.
