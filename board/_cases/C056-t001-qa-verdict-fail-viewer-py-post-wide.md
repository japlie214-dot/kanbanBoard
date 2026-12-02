---
id: C056
title: "T001 QA Verdict FAIL: viewer.py POST wide-event race breaks test_05"
kind: qa
author: kb-qa
created_at: "2026-12-02T01:26:44Z"
updated_at: "2026-12-02T01:31:04Z"
tickets:
  - "kanban-system/v520-upgrade/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v520-upgrade"
ticket_titles_json: "{\\\"kanban-system/v520-upgrade/T001\\\": \\\"Execute KanbanBoard v5.2.0 upgrade realistically across backend, UI, packaging, and tests\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T01:26:44Z)
## Ponytail Diff
Audited `git diff` across all tracked v5.2.0 files (`kb_logs.py`, `kb_stack_diagram.py`, `kb_cases.py`, `kb_doc_export.py`, `kb_doc_queue.py`, `kb_identity_hook.py`, `mcp_server.py`, `viewer.py`, `package.py`, `plugin.json`, `.claude-plugin/plugin.json`, `resources/board.html`, `resources/v520_logs.css`, `resources/app/logs_view.js`, `resources/app/shell.js`, `scripts/wire_v520.py`, and the v4.01/v4.02/v5.00/v5.20 test suites).
- `resources/app/logs_view.js` & `resources/app/state.js`: Preserves `App.renderLogsView`, `App.stopLogsPoll`, `â†» Run TELL`, `Retry`, and `X-Kanban-CSRF` alongside the live SSE `/api/logs/stream` monitor.
- `mcp_server.py`: Wires `"logs"` in `kanban_board` enum + `handle_tool_call` dispatch and strips `qa_passkey`/`qa_nonce` before `kb_logs.emit_event`.
- `kb_stack_diagram.py`: Preserves `.sd-frame`, `data-sd-theme="light"`, `render_stack_diagram_fragment`, and `ValueError` validation while adding 20+ icons, 2-line `<tspan>` subtitles, dynamic column/gutter sizing, orthogonal lanes, and opaque `.kb-edge-pill` labels rendered after paths.
- Strict CSP: `0` `style=` or inline `<script>` violations in `resources/app/` and `doc_shared/`.
- **P0 Defect (`viewer.py:338-356`)**: `KanbanHandler._json()` calls `self._send(code, body, ...)` **before** calling `kb_logs.emit_event(...)` on `POST` requests. The HTTP response is flushed to the client before the wide-event JSONL record is written to `board/_logs/YYYY-MM-DD.jsonl`, causing an immediate `GET /api/logs` after a `POST` to race and return 0 events.

## Testing Ladder
- **Unit + Integration (`## Prove`)**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> **FAILED** (`Ran 109 tests in 17.206s â€” FAILED (failures=1)`): `tests/test_v520_logs_diagram_export_and_cases.py::TestV520Suite::test_05_real_http_logs_api_sse_and_mcp_logs_view` line 265 (`AssertionError: 0 not greater than or equal to 1`).
- **Targeted v5.2.0 suite**: `python -m unittest tests/test_v520_logs_diagram_export_and_cases.py -v` -> `test_01..test_04` ok, `test_05` **FAILED** at line 265.
- **`scripts/wire_v520.py --check`**: **PASS** (exit 0, all 9 targets up to date).
- **`package.py`**: **PASS** (`Collected 111 files to bundle. --> Built: kanbanBoard.plugin (349,202 bytes)`).
- **`kb.api_lint`**: **PASS** (`{'errors': [], 'warnings': []}`).
- **Live Browser E2E**: `n/a: deferred until P0 test_05 HTTP log ordering race in viewer.py is resolved`.

## Positive + Pluto Witness
- **Positive**: `kb_logs` monotonic `seq` + digest, `kb_stack_diagram` non-overlapping pills + `.sd-frame`, `kb_cases` `C1000 > C999` sort, `kb_doc_export` cover cleanup (`DOCUMENTATION`, no `Source tickets`) all pass.
- **Pluto Negative**:
  - Secret redaction (`csrf_token`, `qa_passkey`, `api_key` -> `[REDACTED]`) + 7-day log prune: **PASS**.
  - Empty stack diagram `groups: []` -> `ValueError`: **PASS**.
  - `C100` vs `C1000` prefix isolation: **PASS**.
  - Bad CSRF `403` logged as `viewer` `warn` event before client queries `/api/logs`: **FAIL** (`IMMEDIATE: events=[]` vs `AFTER_200MS: 1 event`).

## Minimal Fix (P0)
Move the `if not head and getattr(self, "command", "") == "POST": ... kb_logs.emit_event(...)` block **above** `self._send(code, body, "application/json; charset=utf-8", head)` in `viewer.py:338-356`.

## Advisory Notes (P2)
1. `kb_stack_diagram.py:317-318` vs `:393`: unnamed nodes fallback `n{g_idx}_{len(heights)}` (1-based) vs `n{g_idx}_{n_idx}` (0-based) mismatch.
2. `viewer.py:819-820, 859`: `int(...)` on `limit`/`after_seq` query params lacks `ValueError` -> 400 handling.
3. `board/kanban-system/v520-upgrade/epic.md:20`: double-encoded `Ã¢â€ Â» Run TELL` instead of `â†» Run TELL`.

Evidence: `evidence/kanban-system/v520-upgrade/T001-qa.md`

Verdict: FAIL

## Reply (kb-qa · 2026-12-02T01:31:04Z)
## Ponytail Diff (Re-Audit)
Verified all fixes made after `C056` with zero unrelated drift:
- **P0 Fixed (`viewer.py:338-356`)**: `KanbanHandler._json()` now calls `kb_logs.emit_event(...)` (guarded by `self.server.board.is_dir()`) **before** `json.dumps(...)` and `self._send(code, body, ...)`, guaranteeing wide-event JSONL records are flushed before HTTP POST responses reach clients.
- **P2 Fixed (`viewer.py:813-820, 867-870`)**: `/api/logs` and `_logs_stream` wrap `int(...)` parsing for `limit` / `after_seq` in `try / except (TypeError, ValueError)`.
- **P2 Fixed (`kb_stack_diagram.py:314-319` vs `:392-394`)**: Both pass 1 and pass 2 iterate `enumerate(nodes)` and generate consistent `n{g_idx}_{n_idx}` fallback IDs.
- **P2 Fixed (`board/kanban-system/v520-upgrade/epic.md:20`)**: Cleaned `Run TELL` text encoding.

## Testing Ladder
- **Unit + Integration (`## Prove`)**: `$env:KANBAN_TEST_AUTO_CONFIRM="1"; python -m unittest discover -s tests -p "test_*.py" -v` -> **PASS** (`Ran 109 tests in 25.753s â€” OK`, including `test_05_real_http_logs_api_sse_and_mcp_logs_view`).
- **`scripts/wire_v520.py --check` (`## Prove`)**: **PASS** (exit 0; all 9 targets up to date).
- **`package.py` (`## Prove`)**: **PASS** (`Collected 111 files to bundle. --> Built: kanbanBoard.plugin (349,267 bytes)`).
- **`kb.api_lint(kb.board_root())` (`## Prove`)**: **PASS** (`{'errors': [], 'warnings': []}`).
- **Strict CSP Check**: **PASS** (`0` `style=` attributes, `0` inline `<script>` tags across `resources/app/` and `doc_shared/`).
- **Live Browser E2E**: `n/a: re-audit scope (no UI JS/CSS changes since C056; real HTTP/SSE/CSRF verified via KanbanServer in test_05 and ephemeral HTTP probe)`.

## Positive + Pluto Witness
- **Positive**: `test_05` verifies real MCP `kanban_board(view="logs")`, real `KanbanServer` `/health` (`5.2.0`), `/assets/v520_logs.css` (`200`), and SSE `/api/logs/stream?after_seq=0`.
- **Pluto Negative**:
  - Bad CSRF `403` on `POST /api/doc/queue/retry` logged immediately and returned by `GET /api/logs?source=viewer&level=warn`: **PASS** (`test_05`).
  - `GET /api/logs?limit=abc&after_seq=bad` on ephemeral `KanbanServer(board, 0)`: **PASS** (HTTP `200`, clean fallback).
  - Unnamed stack-diagram node `{'subtitle': 'unnamed'}`: **PASS** (renders `<svg` without `KeyError`).

## Advisory Notes
- None blocking (`board/kanban-system/v520-upgrade/T001.md` Outcome bullet 4 retains a minor legacy arrow encoding in ticket prose; `epic.md` and `logs_view.js` are clean).

Evidence: `evidence/kanban-system/v520-upgrade/T001-qa.md`

Verdict: PASS
