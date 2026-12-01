---
id: C047
title: "QA PASS: kanban-system/kb-doc-e2e/T001 (kb-doc E2E runner, queue lock, Logs tab)"
kind: qa
author: kb-qa
created_at: "2026-12-01T07:25:59Z"
updated_at: "2026-12-01T07:25:59Z"
tickets:
  - "kanban-system/kb-doc-e2e/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/kb-doc-e2e"
ticket_titles_json: "{\"kanban-system/kb-doc-e2e/T001\": \"Fix E2E kb-doc auto-TELL runner, cross-process queue, and Web App Logs tab\"}"
attachments:
  - "_cases/attachments/C047/T001-qa.md"
---
## Initial Post (kb-qa · 2026-12-01T07:25:59Z)
## Ponytail Diff
- `kb.py`: `NON_EPIC_DIRS` (`doc`, `identity`) and `is_non_epic_dir()` applied across `resolve_ref`, `api_overview`, `api_list`, `api_lint`, `api_board_payload`.
- `kb_doc_runner.py`: `_extract_agy_stream_text()` handles real `agy.exe` `stream-json` (`result.response`, `step_update.text_delta`, `print_timeout` -> `TimeoutError`, no raw NDJSON fallback); `_run_with_fallback_detailed()` preserves per-attempt diagnostics and `stderr` tail; `terminate_active_processes()` kills active CLI subprocesses.
- `kb_doc_queue.py`: `_queue_lock()` (`_doc_queue.lock` atomic `O_CREAT|O_EXCL` + stale reclaim), `_WORKER_WAKE` immediate wake, `failed_count`/`done_count`, 1200-char `last_error` + `attempts`, `list_all_runs()`, `list_all_logs()`.
- `viewer.py`: `GET /api/doc/logs` (`400` on `../escape`), global `runs` in `GET /api/doc/config`, `POST /api/doc/tell/refresh` `shipped_tickets` fallback, background worker started on bump/refresh/retry/show, `terminate_active_processes()` in `server_close()`.
- Frontend (`resources/board.html`, `resources/app/logs_view.js`, `resources/app/shell.js`, `resources/app/config_view.js`, `resources/v402_app.css`, `doc_shared/shell.js`, `doc_shared/base.css`): 0 inline `style=`, 0 inline `<script>`, 0 `alert(`.

## Testing Ladder
- `unit`: PASS (`test_v4_version_doc_and_runner.py` â€” stream-json, `print_timeout`, stderr tail, `api_lint` ignoring `identity/`)
- `integration`: PASS (`test_v401_queue_export_and_diagram.py`, `test_v402_defaults_and_ui.py` â€” `KanbanServer` HTTP routes & CSP)
- `component`: PASS (static CSP scan of all 7 UI assets)
- `e2e`: n/a: live external CLI execution audited in ticket Execution Log; QA verified HTTP server + queue + store integration without touching port 7890
- Full unittest suite: **104/104 passed in 14.588s**; `wire_v510.py --check` (9/9 ok); `pre_commit_verify_done.py` (`verify-done: OK`); `kb.api_lint` (`0` errors, `0` warnings).

## Positive + Pluto Witness
- Positive: `result.response` & `step_update.text_delta` extraction; `GET /api/doc/logs` & `GET /api/doc/config` global runs; `POST /api/doc/tell/refresh` pulls `["alpha/core/T001"]`.
- Pluto Witness: `finished_reason: "print_timeout"` raises `TimeoutError`; double failure preserves `ACTUAL_CODEX_TAIL_ERROR`; `GET /api/doc/logs?project=..%2Fescape` returns `400`.

## Advisory Notes
- P2: `_queue_lock` deadline force-unlink could race if two processes hit the 5s timeout simultaneously; `kb_version.py:228` skips `("doc", "docs", "_archive")` (could also include `"identity"`).

**Verdict: PASS**

### Attachments
- `_cases/attachments/C047/T001-qa.md`
