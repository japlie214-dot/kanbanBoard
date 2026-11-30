---
id: C020
title: "QA Verdict PASS: kanban-system/ui/T008 collapsed sidebar tooltips, layout overflow, instant render & theme persistence"
kind: qa
author: kb-qa
created_at: "2026-11-30T03:15:05Z"
updated_at: "2026-11-30T03:15:05Z"
tickets:
  - "kanban-system/ui/T008"
projects:
  - "kanban-system"
epics:
  - "kanban-system/ui"
ticket_titles_json: "{\"kanban-system/ui/T008\": \"Fix collapsed sidebar hover positioning & nav tooltips, layout overflow, instant sidebar render, and theme persistence\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T03:15:05Z)
## Ponytail Diff
- `resources/app/state.js`: Added `App.showHoverCard(targetEl, html)` and `App.hideHoverCard()` using `getBoundingClientRect()` centered vertically beside the hovered element and clamped within `[8, window.innerHeight - h - 8]`. Only active when `#v42-sidebar` has `.collapsed`.
- `resources/app/sidebar.js`: Wired project rows (`mouseenter`, `focus`, `mouseleave`, `blur`) to `App.showHoverCard` / `App.hideHoverCard`; renders project list and syncs topbar immediately after `/api/board?summary=1` before awaiting `/api/version/history` hydration.
- `resources/app/shell.js`: Wired all 7 collapsed sidebar controls (`#v42-collapse-btn`, `#v42-nav-board`, `#v42-nav-docs`, `#v42-nav-identity`, `#v42-nav-cases`, `#v42-nav-config`, `#v42-btn-theme`) to `App.showHoverCard` / `App.hideHoverCard`, hid hover card on collapse toggle and `.v42-sb-menu` / `.v42-proj-scroll` scroll, and added `Escape` key handler to close `#v42-ver-drawer`.
- `resources/v402_app.css`: Added `body.v42-mounted .column { max-height: 100%; }` and `height: auto` on `main.workspace`, centered `.v42-sidebar.collapsed .v42-sb-foot`, constrained `.v42-board-controls .search-input` and `.select-input`, and tuned `.v42-hover-card` bounds.
- `resources/v500_identity.js`: Restores `localStorage.getItem("kb-theme")` (`light` | `dark`) on init and persists `kb-theme` on `#v5-btn-theme` click.
- Strict CSP: 0 inline `style=` attributes across `resources/app/*.js` and `resources/v500_identity.js`.

## Testing Ladder
- Unit (`tests.test_v402_defaults_and_ui`): 3/3 OK (0.835s).
- Unit/Integration (`tests.test_v500_identity_and_hooks`): 6/6 OK (7.475s).
- Component (`node -e` JS syntax + `vm` DOM/localStorage harness): PASS.
- Wiring & Pre-commit (`wire_v500.py --check`, `pre_commit_verify_done.py`): 6/6 [ok], `verify-done: OK`.
- E2E: `n/a: live browser GUI interaction covered at HTTP/asset route level by viewer tests and VM component harness; full test_viewer_server_and_ui_payload_masterclass skipped without interactive OS dialog`.

## Positive + Pluto Witness
- Positive: `showHoverCard` aligns `hc.style.top` to `196px` for `rect.top=200, h=40` when collapsed; `v500_identity.js` restores `light` and persists `dark` on toggle.
- Pluto Negative: `showHoverCard` clamps out-of-bounds rects to `8px` and `752px`, stays hidden when sidebar is expanded or target is `null`; `v500_identity.js` ignores invalid `kb-theme="neon"`; `/doc/..%2Fescape` and empty `/api/case/reply` return HTTP 400.

## Advisory Notes
- P2: `shell.js` checks `if (global.localStorage)` without `try/catch` (matching existing line 187), unlike `v500_identity.js` and `board.js`.

Verdict: PASS
