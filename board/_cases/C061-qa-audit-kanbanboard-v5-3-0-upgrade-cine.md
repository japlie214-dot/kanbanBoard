---
id: C061
title: "QA Audit: KanbanBoard v5.3.0 upgrade (CinemaEngine v2, targeted feedback, doc UX)"
kind: qa
author: kb-qa
created_at: "2026-12-02T03:05:46Z"
updated_at: "2026-12-02T03:05:46Z"
tickets:
  - "kanban-system/v530-upgrade/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v530-upgrade"
ticket_titles_json: "{\"kanban-system/v530-upgrade/T001\": \"Execute KanbanBoard v5.3.0 upgrade realistically with backwards-compatible CinemaEngine v2, targeted feedback, and doc UX\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T03:05:46Z)
## Ponytail Diff
Audited the `kanban-system/v530-upgrade/T001` tracked diff and new v5.3.0 files (`kb_doc_store.py`, `kb_doc_runner.py`, `kb_doc_v401.py`, `viewer.py`, `mcp_server.py`, `resources/app/shell.js`, `doc_prompts/SHOW-GUIDE.md`, `doc_shared/cinema-engine.js`, `doc_shared/v530_doc.css`, `doc_shared/v530_doc_enhancer.js`, `doc_shared/shell.js`, `doc_shared/starter-template.html`, `package.py`, `plugin.json`, `.claude-plugin/plugin.json`, `scripts/wire_v520.py`, `scripts/wire_v530.py`, `tests/test_v530_show_feedback_and_autoreload.py`, version test tuples, `dist/kanbanBoard.plugin`, and `board/kanban-system/v530-upgrade/epic.md`):
- **CinemaEngine v2 (`doc_shared/cinema-engine.js`)**: Preserves all v1 APIs (`createCinemaStage`, `ditherRect`, `drawCallout`, `drawHudCapsule`, `drawScanlinesAndVignette`, `springTrack`, `springProgress`, `SPRING`, `BAYER_4X4`, `springMove` 5-arg overload, `.cinema-*` DOM classes) alongside all v2 helpers (`mount`, `withCamera`, `drawSafeHud`, `drawBackdrop`, `drawVignette`, `drawStarPath`, `drawCapsule`, `drawSocket`, `drawKeyPiece`, `drawPipe`, `drawBrassTag`, `drawSparks`, `boilOffset`, `lerp`, `smoothstep`, `destroy()`).
- **Targeted Feedback & `source_tickets` Merge**: `kb_doc_store.add_feedback`/`list_feedback` isolate `tell` vs `show` targets and coerce legacy/invalid targets to `tell`; `kb_doc_runner.build_tell_prompt` filters `target="tell"`; `kb_doc_v401.build_show_context_v401` filters `target="show"`; `viewer.py` forwards `target` on `POST /api/doc/feedback`; `upsert_section` merges `source_tickets` across versions.
- **Strict CSP (`doc_shared/` & `resources/`)**: Zero inline `<script>` tags, zero inline `style=` attributes, zero `alert(`, zero `Math.random(`.

## Testing Ladder
- **Unit**: `test_01_cinema_engine_v2_and_v1_compat_plus_csp` & `test_02_targeted_feedback_filtering_source_tickets_merge_and_prompts` â€” PASS
- **Integration**: `test_03_wire_v530_idempotency_and_live_http_routes` (live `KanbanServer` `/health` 5.3.0, `/doc-shared/*`, `/doc_shared/*`, `/api/doc/show.js` `Cache-Control: no-store`, `POST /api/doc/feedback` `target="show"`) â€” PASS
- **Component**: `doc_shared/shell.js`, `doc_shared/v530_doc_enhancer.js`, `doc_shared/v530_doc.css`, `doc_shared/starter-template.html` bottom action bar, CSS tooltips, `#v53-fb-target` default, `&bust=` reload â€” PASS
- **E2E / `## Prove`**:
  - `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 112 tests in 54.695s`, `OK`
  - `python C:\Projects\kanbanBoard\scripts\wire_v530.py --check` -> exit `0` (all 9 targets up to date)
  - `python C:\Projects\kanbanBoard\package.py` -> `115` files bundled into `dist/kanbanBoard.plugin` (`363,458` bytes)
  - `python -c "import kb; print('LINT:', kb.api_lint(kb.board_root()))"` -> `LINT: {'errors': [], 'warnings': []}`

## Positive + Pluto Witness
- **Positive**: `target="show"` feedback appears in `build_show_context_v401` / `build_show_prompt` and not `build_tell_prompt`; `upsert_section` merges `source_tickets`; live `POST /api/doc/feedback` persists `target="show"` and `/api/doc/show.js` returns `Cache-Control: no-store`.
- **Pluto Negative**: Legacy untargeted feedback rows default to `"tell"`; invalid `target="bogus"` coerces to `"tell"` without polluting `"show"`; CSP scan finds zero inline `style=`, zero inline `<script>`, zero `alert(`, zero `Math.random(`.

## Advisory Notes
- `P2`: `doc_shared/v530_doc_enhancer.js` runs a secondary `pollDocCompletion` interval alongside `shell.js`'s `pollQueueStatus()`; if `autoReloadShow` mounts a stage immediately before `shell.js` replaces `rootEl.innerHTML` in `renderShell()`, the enhancer's stage `destroy()` is not called by `shell.js`.
- `P2`: `tests/test_v530_show_feedback_and_autoreload.py:171` calls `httpd.server_close()` without `httpd.shutdown()` in `finally` (daemon thread exits cleanly; no handle errors observed).

## Verdict: PASS
Evidence report: `evidence/kanban-system/v530-upgrade/T001-qa.md`
