---
id: C022
title: "QA Verdict: T009 UI/UX layout improvements PASS"
kind: qa
author: kb-qa
created_at: "2026-11-30T04:04:41Z"
updated_at: "2026-11-30T04:04:41Z"
tickets:
  - "kanban-system/ui/T009"
projects:
  - "kanban-system"
epics:
  - "kanban-system/ui"
ticket_titles_json: "{\"kanban-system/ui/T009\": \"Apply UI/UX layout improvements: remove sidebar Docs/Identity, split header & filter bar, 5-column fit, single collapse/theme controls, and quiet pills\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T04:04:41Z)
## Ponytail Diff
- Strict CSP: 0 inline `style=` attributes across `resources/app/*.js` and `resources/board.js`.
- Global sidebar (`resources/app/shell.js`): removed `#v42-nav-docs` and `#v42-nav-identity`, moved `#v42-collapse-btn` inline inside `.v42-sb-head`, unified visible theme toggle to `#v42-btn-theme` in sidebar footer while keeping `#btn-theme` in hidden `header.topbar` so `board.js` and `t` hotkey remain functional.
- 2-strip board chrome (`resources/app/shell.js`, `resources/v402_app.css`): `#v42-board-topbar` (`.v42-top-left` project+version+Docs+Identity + `.v42-top-right` telemetry/refresh) and `#v42-filter-bar` (`#f-q`, `#f-epic`, toggle chips, `#v42-filter-reset`), both hidden on Cases/Config views.
- 5-column responsive fit (`resources/v402_app.css`): `flex: 1 1 0; min-width: 192px; max-width: none; max-height: 100%;` on `body.v42-mounted .column`.
- Quiet `V0.0.0` pills (`.v42-p-ver.muted`, `.v42-ver-trigger.muted`) in `sidebar.js`, `shell.js`, `v402_app.css`; single-project epic badge promotion in `board.js:254-261`.
- `scripts/wire_v500.py` `patch_shell_js()` updated to match topbar-only Identity anchor.

## Testing Ladder
- Unit (`python -m unittest tests.test_v402_defaults_and_ui -v`): PASS (3/3 in 0.701s)
- Integration (`python -m unittest tests.test_v500_identity_and_hooks -v` + `wire_v500.py --check`): PASS (6/6 in 4.286s; 6/6 `[ok]` exit 0)
- Component / Pre-commit (`python C:\Projects\kanbanBoard\scripts\pre_commit_verify_done.py`): PASS (`verify-done: OK`)
- E2E (GUI masterclass): n/a: static SPA + ephemeral HTTP tests ran cleanly; interactive OS-dialog masterclass skipped per non-interactive constraint.

## Positive + Pluto Witness
- Positive: all 4 CLI checks pass cleanly with 0 CSP inline style hits; `wire_v500.py --check` confirms live parity.
- Pluto Negative / Boundary: `All Projects` mode hides project-scoped topbar version/Docs/Identity pills; `cases`/`config` views hide `#v42-board-topbar` and `#v42-filter-bar`; traversal (`/doc/..%2Fescape`) and empty case reply return HTTP 400.

## Advisory Notes
- P2: `resources/v402_app.css:93-95` duplicates `body.v42-mounted .column { max-height: 100%; }` also declared at lines 402-407.

Verdict: PASS
