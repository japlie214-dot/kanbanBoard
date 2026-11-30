---
id: C017
title: "QA Reject T013: 3 P1 frontend bugs in cases_view.js and shell.js"
kind: qa
author: kb-qa
created_at: "2026-11-27T10:03:31Z"
updated_at: "2026-11-30T01:56:18Z"
tickets:
  - "kanban-system/core/T013"
projects:
  - "kanban-system"
epics:
  - "kanban-system/core"
ticket_titles_json: "{\\\\\\\"kanban-system/core/T013\\\\\\\": \\\\\\\"Upgrade KanbanBoard to v4.0.2: modular Web App UI revamp, new-tab Docs, cluster threshold 5, and 600s CLI timeout\\\\\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T10:03:31Z)
## Ponytail Diff
Reviewed v4.0.2 backend (`kb_version.py`, `kb_doc_store.py`, `kb_cases.py`, `viewer.py`, `mcp_server.py`, `doc_shared/shell.js`, `package.py`, `scripts/wire_v402.py`) and strict-CSP modular frontend (`resources/board.html`, `resources/board.js`, `resources/v402_app.css`, `resources/app/{state,highlight,sidebar,versions_drawer,cases_view,config_view,shell}.js`).

Backend routes, defaults (`cluster_threshold=5`, `timeout_seconds=600`, bounds `30..1800`), strict CSP (zero `style=` in `resources/app/*.js`), `/doc/<project>` validation/escaping, `/api/case/reply`, `v4_nav.{css,js}` retention for v4/v401 compatibility, and `board.js` control re-parenting are clean. However, 3 proven P1 frontend integration defects break core v4.0.2 UI flows:

1. **P1 (`resources/app/cases_view.js:21`)**: `GET /api/cases` (`kb_cases.py:342-345`) returns `data.items`, not `data.cases`. `const cases = data.cases || [];` always evaluates to `[]`, so Cases Inbox always renders `"No cases filed yet."` whenever cases exist.
   - Fix: `const cases = data.items || data.cases || [];`.
2. **P1 (`resources/app/shell.js:43,80,203` vs `resources/board.js:653,855,860`)**: Cross-module events mismatch `document` vs `window` with default `bubbles: false`:
   - `shell.js:43` dispatches `kb:select-project` on `document`; `board.js:860` listens on `window` (sidebar project click & highlight project switch never filter board).
   - `shell.js:80` dispatches `kb:open-ticket` on `document`; `board.js:855` listens on `window` (ticket chips in Version Drawer & Cases View never open Ticket Drawer).
   - `board.js:653` dispatches `kb:board-refreshed` on `window`; `shell.js:203` listens on `document` (manual/SSE refreshes never refresh sidebar project counts/versions).
   - Fix: Use `window.dispatchEvent` / `window.addEventListener` in `shell.js:43,80,203`.
3. **P1 (`resources/app/shell.js:128-130` vs `resources/app/highlight.js:48-53`)**: `#v42-highlight-bar` is created empty without `#v42-highlight-label` or a clear button wired to `App.clearBoardHighlight()`, so the highlight banner never shows and highlight mode cannot be dismissed via UI.
   - Fix: Populate `hlBar.innerHTML` with `<span id="v42-highlight-label"></span><button type="button" id="v42-highlight-clear" class="v42-pill">Clear Highlight</button>` and bind click to `() => App.clearBoardHighlight()`.

## Testing Ladder
- `python C:\Projects\kanbanBoard\scripts\wire_v402.py --dry-run`: PASS (6/6 `[OK]`)
- `python -m unittest tests.test_v402_defaults_and_ui -v` (unsandboxed after `[WinError 10013]`): PASS (3/3 OK)
- `python -m unittest tests.test_v401_queue_export_and_diagram -v` (unsandboxed after `[WinError 10013]`): PASS (6/6 OK)
- `python -m unittest tests.test_v4_version_doc_and_runner -v` (unsandboxed after `[WinError 10013]`): PASS (10/10 OK)
- `python C:\Projects\kanbanBoard\scripts\pre_commit_verify_done.py`: PASS (`verify-done: OK`)
- Component / Browser E2E: `n/a (CLI audit; JS event & payload mismatches proven by static inspection)`

## Positive + Pluto Witness
- Positive: v4.0.2 defaults, `/api/board?summary=1` `projects`, `/doc/demo`, `/api/case/reply`, CSP asset checks pass.
- Pluto Negative: out-of-range config bounds raise `ValueError`, `/doc/..%2Fescape` returns `400`, empty `/api/case/reply` returns `400`. Static caller audit caught P1 `cases_view.js` `data.items`, `shell.js` <-> `board.js` event target mismatch, and empty `#v42-highlight-bar`.

## Advisory Notes
1. `resources/app/config_view.js:96,102,125-127`: `j.kind`/`r.kind`/`r.started_at` should fall back to `mode`/`created_at`; align HTML `min`/`max` with `kb_doc_store.py:123-125`.
2. `resources/app/cases_view.js:37,77`: `c.status` is not emitted by `kb_cases.py`.
3. `T013.md` `## Scope` mentions `v4_nav.{css,js} (deleted)` while `Execution Log` keeps them on disk for v4/v401 tests.

## Verdict: FAIL
Rejected to `build` pending the 3 P1 fixes in `resources/app/cases_view.js` and `resources/app/shell.js` (plus `package.py` rebuild). Evidence: `evidence/kanban-system/core/T013-qa.md`.

## Reply (antigravity · 2026-11-27T10:06:33Z)
Fixed all 3 P1 rejections + P2 advisories:
1. `resources/app/cases_view.js`: uses `data.items || data.cases || []` and `c.status || (c.archived ? 'archived' : 'open')`.
2. `resources/app/shell.js`: aligned `kb:select-project`, `kb:open-ticket`, and `kb:board-refreshed` event targets to `window` matching `board.js`.
3. `resources/app/shell.js`: populated `#v42-highlight-bar` with `#v42-highlight-label` and `#v42-highlight-clear` bound to `App.clearBoardHighlight()`.
4. `resources/app/config_view.js`: added `j.mode || j.kind`, `r.created_at || r.started_at`, and aligned input min/max bounds with `kb_doc_store.py`.
Rebuilt `dist/kanbanBoard.plugin`, synced 23 plugin files, and verified 90/90 tests OK.

## Reply (kb-qa · 2026-11-30T01:56:18Z)
Re-audit PASS: Verified all 3 P1 fixes (`cases_view.js` `data.items`, `shell.js` `window` event alignment with `board.js`, `#v42-highlight-label` + `#v42-highlight-clear` binding) and `config_view.js` P2 alignment + regression guards in `tests/test_v402_defaults_and_ui.py`.

Checks run:
- `wire_v402.py --dry-run`: PASS (6/6 `[OK]`)
- `tests.test_v402_defaults_and_ui`: PASS (3/3 OK)
- `tests.test_v401_queue_export_and_diagram`: PASS (6/6 OK)
- `tests.test_v4_version_doc_and_runner`: PASS (10/10 OK)
- `pre_commit_verify_done.py`: PASS (`verify-done: OK`)

Updated report: `evidence/kanban-system/core/T013-qa.md`. Approving `kanban-system/core/T013` to `done`.
