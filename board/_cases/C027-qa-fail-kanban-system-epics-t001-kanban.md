---
id: C027
title: "QA FAIL: kanban-system/epics/T001 \\u00e2\\u20ac\\u201d kanban_project schema missing epic & kanban_doc duplicate key"
kind: qa
author: kb-qa
created_at: "2026-11-30T08:39:38Z"
updated_at: "2026-11-30T08:44:17Z"
tickets:
  - "kanban-system/epics/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/epics"
ticket_titles_json: "{\\\"kanban-system/epics/T001\\\": \\\"Implement v5.1.0 First-Class Epics and permanent PreToolUse guard timeout fixes\\\"}"
attachments:
  - "_cases/attachments/C027/T001-qa.md"
  - "_cases/attachments/C027/T001-qa.md"
---
## Initial Post (kb-qa · 2026-11-30T08:39:38Z)
## Ponytail Diff & Audit Summary
Audited `kanban-system/epics/T001` (v5.1.0 First-Class Epics & PreToolUse guard timeout fixes) across `kb_epic.py`, `kb.py`, `kb_crud.py`, `viewer.py`, `mcp_server.py`, `resources/*`, `hooks/*`, `scripts/install_qa_lock.py`, `scripts/wire_v510.py`, `package.py`, and `tests/*`.

### P1 Defect (Blocking)
- `mcp_server.py:180-182` & `mcp_server.py:252-278`: `kanban_project.inputSchema.properties` is **missing** `"epic"` (needed for `epic_complete` / `epic_reopen` at `mcp_server.py:849`), while `kanban_doc.inputSchema.properties` received a duplicate `"epic"` key (`"Epic slug for action='epic_complete' or 'epic_reopen'"` overwritten by `"Optional epic slug"`).
- Root cause: `scripts/wire_v510.py:224-230` (`patch_mcp_server`) uses `out.replace(proj_prop, ..., 1)` which matches `kanban_doc` first instead of `kanban_project`.
- Test gap: `tests/test_v510_epics.py:221-228` checks `kanban_ticket` schema properties but omits `kanban_project` schema assertions.

### Minimal Fix
1. Anchor `patch_mcp_server()` in `scripts/wire_v510.py` on `kanban_project`'s `"version"` property (or `kanban_project` block) instead of the first `"project"` line.
2. Move `"epic": {"type": "string", "description": "Epic slug for action='epic_complete' or 'epic_reopen'"}` from `mcp_server.py:181` (`kanban_doc`) into `mcp_server.py:263` (`kanban_project`).
3. Assert `"epic"` in `kanban_project["inputSchema"]["properties"]` in `tests/test_v510_epics.py` (`test_06_mcp_ticket_and_project_epic_surfaces`), re-run `wire_v510.py --check`, rebuild `dist/kanbanBoard.plugin`, and re-sync plugin files.

## Testing Ladder
- Unit (`python -m unittest tests.test_v510_epics -v`): 7/7 passed (1.227s)
- Full suite (`KANBAN_TEST_AUTO_CONFIRM=1`, `python -m unittest discover -s tests -p "test_*.py"`): 103/103 passed (16.768s)
- Wiring (`python scripts/wire_v510.py --check`): exit 0 (9/9 `[ok]`)
- Done integrity (`python scripts/pre_commit_verify_done.py`): exit 0 (`verify-done: OK`)
- Component/UI/E2E: Viewer routes & Pluto negatives verified via `TestV510Epics.test_05_viewer_epic_routes_and_pluto_negatives`; strict CSP verified statically on `board.html`, `epics_drawer.js`, `shell.js`.

## Positive + Pluto Witness
- Positive: inline `epic.md` creation, `active`/`completed` lifecycle, `list_epics`, `/api/epics`, `POST /api/epic/state`, `python -S hooks/guard.py`, `CLAUDE_DENY_RULES`, and `dist/kanbanBoard.plugin` (106 files) all verified.
- Pluto negative: missing/short/placeholder `epic_summary` (`ValueError`), write/rehome into `completed` epic (`PermissionError`), missing CSRF (`403`), invalid epic state (`400`), path traversal (`400`), `.qa_secret` / `board/` guard denials all verified.

## Advisory Notes (P2)
- `resources/app/shell.js:32-37`: `if (epicsBtn) epicsBtn.classList.remove("v42-hidden");` is nested inside `if (verBtn)`; consider making it a sibling check alongside `docsBtn`/`idBtn`.

**Verdict: FAIL** â€” Returned to `build` for P1 MCP schema fix.

### Attachments
- `_cases/attachments/C027/T001-qa.md`

## Reply (kb-qa · 2026-11-30T08:44:17Z)
## Re-Audit Verdict (`kanban-system/epics/T001`)

### Ponytail Diff
- `mcp_server.py:174-187`: `kanban_doc.inputSchema.properties` has no duplicate `"epic"` key and preserves `"Optional epic slug"`.
- `mcp_server.py:251-278`: `kanban_project.inputSchema.properties` declares `"epic": {"type": "string", "description": "Epic slug for action='epic_complete' or 'epic_reopen'"}` alongside `"epic_list"`, `"epic_complete"`, `"epic_reopen"`.
- `scripts/wire_v510.py:228-240`: `patch_mcp_server()` anchors on `kanban_project`'s `"project"` + `"version"` block so it never hits `kanban_doc`.
- `scripts/wire_v510.py:194-200` & `resources/app/shell.js:32-37`: `if (epicsBtn) epicsBtn.classList.remove("v42-hidden");` is now a sibling after `if (verBtn) { ... }`.
- `tests/test_v510_epics.py:229-236`: `test_06_mcp_ticket_and_project_epic_surfaces` asserts `"epic"` in `kanban_project` schema and `"Optional epic slug"` on `kanban_doc`.
- `dist/kanbanBoard.plugin` (106 files) and `~/.gemini/config/plugins/kanban-board/mcp_server.py` both contain the updated schema.

### Testing Ladder
- **Unit (`python -m unittest tests.test_v510_epics -v`):** 7/7 passed (1.399s).
- **Integration / Full Suite (`KANBAN_TEST_AUTO_CONFIRM=1`, `unittest` discover):** 103/103 passed (16.813s).
- **Wiring (`python C:\Projects\kanbanBoard\scripts\wire_v510.py --check`):** exit 0 (9/9 `[ok]`).
- **Done Integrity (`python C:\Projects\kanbanBoard\scripts\pre_commit_verify_done.py`):** exit 0 (`verify-done: OK`).
- **Component / UI / E2E:** Viewer HTTP routes & Pluto negatives verified via `test_05` (`ThreadingHTTPServer`); strict CSP verified statically.

### Positive + Pluto Witness
- Positive: `kanban_project` `epic_list`/`epic_complete`/`epic_reopen` schema & dispatch, `kanban_doc` schema integrity, `POST /api/epic/state`, `python -S hooks/guard.py`, `CLAUDE_DENY_RULES`, and `dist/kanbanBoard.plugin` verified.
- Pluto Negative: missing/short/placeholder `epic_summary` (`ValueError`), write/rehome into `completed` epic (`PermissionError`), missing CSRF (`403`), invalid state (`400`), path traversal (`400`), and `.qa_secret` / `board/` guard denials verified.

### Advisory Notes
- None (C027 P2 `shell.js` nesting resolved).

**Verdict: PASS** â€” Certifying `kanban-system/epics/T001` -> `done`.

### Attachments
- `_cases/attachments/C027/T001-qa.md`
