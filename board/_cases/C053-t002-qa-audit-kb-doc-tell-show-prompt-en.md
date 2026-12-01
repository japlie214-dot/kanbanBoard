---
id: C053
title: "T002 QA Audit: kb-doc TELL/SHOW prompt enrichment + live WIP animation (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-01T08:39:30Z"
updated_at: "2026-12-01T08:39:30Z"
tickets:
  - "kanban-system/kb-doc-e2e/T002"
projects:
  - "kanban-system"
epics:
  - "kanban-system/kb-doc-e2e"
ticket_titles_json: "{\"kanban-system/kb-doc-e2e/T002\": \"E2E kb-doc TELL/SHOW prompt enrichment + per-page live WIP animation\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T08:39:30Z)
## Ponytail Diff
- `kb_doc_runner.py`: Added `_read_ticket_excerpt` (900-char frontmatter-stripped excerpt), `_read_epic_summaries` (500-char `epic.md` summary), enriched `build_tell_prompt` with `epic_docs` and ticket `details`, added single-turn strict JSON / zero-tool rule to `build_tell_prompt` and `build_show_prompt`, added `engine.createCinemaStage(...)` helpers to `build_show_prompt`, and appended `raw_text[:200]` on parse exceptions in `_run_with_fallback_detailed`.
- `kb_doc_store.py`: Recorded `source_tickets` in `manifest.json` section entries in `upsert_section`.
- `doc_shared/shell.js` & `doc_shared/base.css`: Added `sectionWipInfo`, `syncWipIndicators`, `EventSource("/events")` with `stopEvents()` cleanup in `destroy()`, `.kb-show-wip-stage` placeholder while SHOW runs, and `await loadManifest()` before showing `"kb-doc finished updating."`.
- `resources/app/shell.js` & `resources/v402_app.css`: Added `syncDocWipStatus()` (`N WIP` pill on `#v42-nav-logs` and `Docs Â· WIP â†—` on `#v42-docs-top-btn`) with timer cleanup when idle.
- `tests/test_v4_version_doc_and_runner.py`, `tests/test_v402_defaults_and_ui.py`, `dist/kanbanBoard.plugin`: Updated unit/UI tests and verified rebuilt plugin zip (107 entries, `testzip() == None`, contains updated assets).

## Testing Ladder
- **Unit & Integration (`## Prove`):**
  - `KANBAN_TEST_AUTO_CONFIRM=1 python -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 104 tests in 47.132s` (`OK`, exit 0).
  - `python C:\Projects\kanbanBoard\scripts\wire_v510.py --check` -> all 9 targets `[ok]` (exit 0).
  - `python -c "import kb; print('LINT:', kb.api_lint(kb.board_root()))"` -> `{'errors': [], 'warnings': []}` (exit 0).
  - `python C:\Projects\kanbanBoard\scripts\pre_commit_verify_done.py` -> `verify-done: OK` (exit 0).
- **Strict CSP:** `doc_shared/` and `resources/app/` contain zero `style=` attributes and zero inline `<script>` tags (`INLINE_SCRIPTS: [] INLINE_STYLES: []`).
- **E2E Living Docs (`chicken-farm`):** Verified `board/chicken-farm/doc/manifest.json` and `sections/{relay-build,simulation}/{meta.json,tell.html,show.js}` contain real `V1.0.0` TELL+SHOW artifacts (`has_show: true`, `source_tickets`, `engine.createCinemaStage(...)`).

## Positive + Pluto Witness
- **Positive:** `build_tell_prompt` includes `epic_docs`, `## Outcome`, and zero-tool rule; `build_show_prompt` on `chicken-farm/relay-build` includes `engine.createCinemaStage` and zero-tool rule; `upsert_section` persists `source_tickets` to `manifest.json`.
- **Pluto Negative:** `_read_ticket_excerpt(td, 'bad/ref') == ''`, `_read_ticket_excerpt(td, 'a/b/T999') == ''`, `_read_epic_summaries(td, 'a', {'missing'}) == {}`, `build_show_prompt(td, 'a', 's')` raises `FileNotFoundError`, and idle `/doc/<project>` renders zero WIP badges (`!jobs.length => null`).

## Advisory Notes (P2)
1. `doc_shared/shell.js` (`syncWipIndicators`): newly appended `.kb-wip-pill` attaches directly to `btn` rather than `.kb-nav-pills` (cosmetic DOM nesting difference vs `renderSidebarGroups`).
2. `doc_shared/shell.js` (`pollQueueStatus`): on job failure while viewing an ungenerated SHOW tab, `renderShell()` does not re-call `renderSection(activeSlug)`.
3. `doc_shared/shell.js`: `evtSource.onmessage` calls `pollQueueStatus()` without debounce.

## Verdict: PASS
Evidence: `evidence/kanban-system/kb-doc-e2e/T002-qa.md`
