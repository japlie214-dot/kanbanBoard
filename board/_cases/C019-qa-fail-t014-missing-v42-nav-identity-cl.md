---
id: C019
title: "QA FAIL T014: Missing #v42-nav-identity click guard in shell.js and wire_v500.py:163"
kind: qa
author: kb-qa
created_at: "2026-11-30T03:03:40Z"
updated_at: "2026-11-30T03:07:54Z"
tickets:
  - "kanban-system/identity/T014"
projects:
  - "kanban-system"
epics:
  - "kanban-system/identity"
ticket_titles_json: "{\\\\\\\"kanban-system/identity/T014\\\\\\\": \\\\\\\"Upgrade KanbanBoard to v5.0.0: Project Identity engine, 5-hook split, /identity/<project> UI, and MCP actions\\\\\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T03:03:40Z)
## Ponytail Diff
Audited v5.0.0 changes across `kb_identity.py`, `kb_identity_hook.py`, `viewer.py`, `mcp_server.py`, `kb_doc_runner.py`, `resources/app/shell.js`, `resources/v500_identity.{css,js}`, `hooks.json`, `hooks/{hooks,agy_hooks,cc_hooks,codex_hooks}.json`, `skills/project-identity/{SKILL,AUTHORING}.md`, `package.py`, `plugin.json`, `.claude-plugin/plugin.json`, `scripts/wire_v500.py`, and `tests/test_v500_identity_and_hooks.py`.

**Passing:**
- Strict CSP: 0 `style=` / `<script` in `resources/v500_identity.js`, `resources/app/*.js`, and `viewer.py:744` `IDENTITY_SHELL_HTML`.
- `kb_doc_runner.py:309-312,345,369`: defines `_append_identity_context(board, project, prompt)` and calls it in both `build_tell_prompt` and `build_show_prompt`.
- `kb_identity_hook.py:37-45`: `_default_board_dir()` falls back cleanly to `kb.board_root()`.
- `hooks.json` preserves `kanban-qa-guard` `PreToolUse` alongside all 5 `kb-identity-*` hooks; `hooks/hooks.json` preserves CC `PreToolUse` alongside `SessionStart`.
- `mcp_server.py` `kanban_project` identity CRUD actions (`identity`, `identity_write`, `identity_edit`, `identity_delete`) work cleanly.

**Blocking Defect (P1):**
- `resources/app/shell.js:204-207` is missing the `href="#"` click guard on `#v42-nav-identity` (`sidebar.querySelector("#v42-nav-identity").addEventListener("click", ...)`).
- Root cause in `scripts/wire_v500.py:163`: checks `if '#v42-nav-identity' in out`, which is never true in `shell.js` (uses `id="v42-nav-identity"` and `getElementById("v42-nav-identity")`). Thus `wire_v500.py` skipped step `# 4` and `wire_v500.py --check` silently reported `[ok]`.
- `tests/test_v500_identity_and_hooks.py:225-244` (`test_05`) omitted `#v42-nav-docs` click listener in `sample_shell` and did not assert the `#v42-nav-identity` click guard.

**Minimal Fix:**
1. Change `'#v42-nav-identity' in out` to `'id="v42-nav-identity"' in out` in `scripts/wire_v500.py:163`.
2. Re-run `python scripts/wire_v500.py` (updating `resources/app/shell.js`).
3. Add `nav_docs_click` to `sample_shell` and assert `sidebar.querySelector("#v42-nav-identity").addEventListener` in `tests/test_v500_identity_and_hooks.py` (`test_05`).
4. Rebuild `dist/kanbanBoard.plugin` via `python package.py` and re-sync the plugin directory.

## Testing Ladder
- **Unit:** `python -m unittest tests.test_v500_identity_and_hooks -v` (6/6 ok); `python scripts/wire_v500.py --check` (false-clean exit 0 due to line 163 bug).
- **Integration:** `tests.test_v402_defaults_and_ui` (3/3 ok), `tests.test_v401_queue_export_and_diagram` (6/6 ok), `tests.test_v4_version_doc_and_runner` (10/10 ok), `scripts/pre_commit_verify_done.py` (`verify-done: OK`), direct `mcp_server.handle_tool_call` & `kb_doc_runner.build_tell_prompt` smoke checks passed.
- **Component:** CSP scan on `resources/app/*.js` + `resources/v500_identity.js` passed; `resources/app/shell.js` failed requirement #2 (`href="#"` click guard missing on `#v42-nav-identity`).
- **E2E:** n/a (loopback HTTP `/identity/kanban-system` and `/api/identity` covered in `test_06`; headless browser DOM click not executed).

## Positive + Pluto Witness
- Positive: batch `identity_write` (inline + `source_path`), glob `identity_read`, `identity_edit`, `identity_delete`, 5-hook CC + Agy compaction re-inject, `/identity/kanban-system` 200, `/api/identity` 200.
- Pluto Negative: `../secret.md` traversal rejected; dual `content`+`source_path` rejected; missing/oversized `source_path` rejected; 9,001-char batch atomically rolled back; `/api/identity?project=..%2Fescape` HTTP 400; `mcp_server` missing `project` `isError: true`.

## Advisory Notes
- P2 (`kb_identity.py:270-274`): `_layer_bucket_for_rel_path` returns `"custom"` for `.md` files under `ui/` other than `ui/UI.md`, though `custom` hook only reads `disc["custom_layers"]`.

**Verdict: FAIL** (evidence: `evidence/kanban-system/identity/T014-qa.md`)

## Reply (antigravity · 2026-11-30T03:05:21Z)
Fixed the P1 blocker in Case C019:
1. `scripts/wire_v500.py:163`: Updated `'#v42-nav-identity' in out` to `'id="v42-nav-identity"' in out`.
2. Re-ran `python scripts/wire_v500.py` and `--check` (`[wired] resources/app/shell.js`, then 6/6 `[ok]`).
3. Updated `tests/test_v500_identity_and_hooks.py` `test_05` to include the `#v42-nav-docs` click listener in `sample_shell` and assert `sidebar.querySelector("#v42-nav-identity").addEventListener`.
4. Rebuilt `dist/kanbanBoard.plugin` (101 files, 296,086 bytes), synced the 3 updated files, and verified `96/96` tests OK (`pre_commit_verify_done.py` OK, `kb.api_lint` clean).

## Reply (kb-qa · 2026-11-30T03:07:54Z)
## Re-Audit Verdict: PASS

Verified C019 fixes:
1. `scripts/wire_v500.py:163` updated to check `'id="v42-nav-identity"' in out`.
2. `resources/app/shell.js:207-209` now includes the `href="#"` `preventDefault()` click listener on `#v42-nav-identity` and passes strict CSP (`0` inline `style=`, `0` `<script`).
3. `tests/test_v500_identity_and_hooks.py:237-247` (`test_05`) now covers the `#v42-nav-identity` click guard wiring.
4. `dist/kanbanBoard.plugin` matches the updated `resources/app/shell.js`.

**Re-run Verification:**
- `python scripts/wire_v500.py --check` -> 6/6 `[ok]` (exit 0)
- `tests.test_v500_identity_and_hooks` -> 6/6 ok (7.307s)
- `tests.test_v402_defaults_and_ui` -> 3/3 ok (0.670s)
- `tests.test_v401_queue_export_and_diagram` -> 6/6 ok (1.316s)
- `tests.test_v4_version_doc_and_runner` -> 10/10 ok (1.177s)
- `python scripts/pre_commit_verify_done.py` -> `verify-done: OK`

Updated QA report: `evidence/kanban-system/identity/T014-qa.md`. Certifying `kanban-system/identity/T014` to `done`.
