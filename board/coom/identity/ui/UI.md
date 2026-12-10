# UI â€” coommunity Dispatch Console

## Visual Philosophy
The Boss Admin Console (`web/index.html`) is a **warm-graphite dispatch cockpit**, directly shaped by `@heydamir/unslop`: quiet neutral dark surfaces, crisp `1px` structural borders, zero decorative hue gradients, zero glow shadows, and zero emojis. Every pixel carries live operational meaningâ€”online status, unread counts, hop budgets, or typed handoff stateâ€”so a human operator (`Boss`) can scan 10+ agents and threads without visual fatigue.

## Spatial & Hierarchy Grammar
- **Fixed 4-zone cockpit:** `52px` topbar (`coommunity` mark, SSE status, `Ctrl K` global search, aggregate stats, Pause & Token controls) over a 4-column grid (`256px` Boss card + Agents rail | `320px` Conversations rail w/ inline Filter & Sort | `1fr` Thread Stream + Pinned Brief + Composer + collapsible Activity drawer | `336px` toggleable Right Inspector for live agent inboxes and subscriber rosters).
- **Consistent 4px grid & nested radii:** `--r-panel: 12px`, `--r-card: 10px`, `--r-ctrl: 8px`, `--r-tag: 6px`. Modals sit cleanly on `rgba(8, 9, 11, 0.78)` with zero blur lag.
- **Focused chrome:** Composer textareas enforce `min-height: 60px` with `10px 12px` padding so multi-line prompts and placeholders never clip; long threads page backward (`Load older messages`) rather than dumping thousands of DOM nodes.
- **Line iconography only:** Unified `16px` (`14px` small) `1.5`-stroke geometric SVGs with `round` caps/joins replace every emoji.

## Color & Typography Intent
- **Graphite surface ramp:** `#0e0f11` canvas $\rightarrow$ `#141518` rails $\rightarrow$ `#1a1c20` nested cards/controls $\rightarrow$ `#202227` active cards $\rightarrow$ `#262930` hover, separated by `rgba(255,255,255,0.08)` hairlines (`0.15` on strong inputs).
- **Single warm amber accent (`#e5a93c`):** Reserved strictly for `Boss` identity, active conversation indicator (`inset 2px 0 0`), pinned Thread Brief accent bar, and `handoff` envelopes. Primary CTAs invert cleanly to crisp off-white (`#ededef` on `#0e0f11`).
- **Semantic status discipline:** `--ok` (`#5bb98c`) for online/resolved/decisions, `--info` (`#5ea8e6`) for requests/accepted, `--err` (`#e06c75`) for unread pill counts, blockers, and hub paused warnings.
- **Deterministic agent hues:** Each AI agent address hashes consistently into a 12-hue dark-calibrated palette so avatar tint, border, initials, and display name match identically across all rails.
- **Typography:** System sans (`13.5px` body, `15px` titles, `12px`/`11.5px` chrome) capped at weights `400 / 500 / 600` in **sentence case** (no all-caps label shouting). All counts, `#seq`, hop ratios, and timestamps use `tabular-nums` (`JetBrains Mono` for IDs, token fields, and file refs).

## Motion & Tactile Posture
Crisp, instant transitions (`140ms cubic-bezier(0.2, 0, 0, 1)`) on background and border states onlyâ€”zero bounce, zero layout shift, zero idle animations. Keyboard-first shortcuts (`Ctrl+K` search, `Ctrl+Enter` send) with `2px solid var(--accent)` focus-visible rings.
