---
name: v520-upgrade
state: completed
summary: Deliver KanbanBoard v5.2.0 unified wide-event logging, stack-diagram overhaul, PDF cleanup, C1000 case fix, and live Logs UI.
repo: .
---

# KanbanBoard v5.2.0 Upgrade Architecture

## Core Components & Contracts
1. **Unified Wide-Event Logging (`kb_logs.py`)**:
   - Canonical JSONL records in `board/_logs/YYYY-MM-DD.jsonl` with automatic 7-day pruning, Windows-safe append locking (`.append.lock`), secret/passkey/nonce/CSRF redaction (`[REDACTED]`), string truncation (`summary <= 200`, `detail <= 400`), and monotonic `seq` ordering.
   - Emits across `mcp` (`mcp_server.py`), `hook` (`kb_identity_hook.py`), `doc` (`kb_doc_queue.py`), and `viewer` (`viewer.py` POST mutations logged before response flush).
   - Exposed via `GET /api/logs`, SSE `GET /api/logs/stream` (clean shutdown via `closing.wait(1.0)`), and MCP `kanban_board(view="logs")` (`_handle_kanban_board_logs`).
2. **Stack Diagram Overhaul (`kb_stack_diagram.py`)**:
   - 20+ crisp SVG icons + filename/keyword inference (`infer_icon_key`) + sanitized `_doc_logo_cache/<key>.svg` lookup.
   - Dynamic column sizing, 2-line `<tspan>` wrapped subtitles, dynamic gutter widths, dedicated orthogonal X-lanes, bottom jump corridor, vertical pill separation, and paths drawn strictly under `.kb-edge-pill` labels.
   - Preserves `.sd-frame[data-sd-theme]` dark/light CSS variable compatibility via `render_stack_diagram_fragment()` and `ValueError` validation on empty groups.
3. **Live Logs UI & Branding (`resources/app/logs_view.js`, `resources/v520_logs.css`, `resources/app/shell.js`, `resources/board.html`)**:
   - Unified `Live Logs & Queue` view retaining `App.renderLogsView`, `App.stopLogsPoll`, `Run TELL`, `Retry`, `X-Kanban-CSRF` (`App.api`), collapsible `kb-doc History`, `Live`/`Paused (N new)` SSE stream buffering, `Copy LLM Digest`, and `level`/`source`/`project`/`trace_id` filtering under strict CSP.
   - Replaces `KB` sidebar mark with `<img src="/assets/logo.svg" ... />` and bumps UI/server/plugin version to `5.2.0`.
4. **Cases & Export Fixes (`kb_cases.py`, `kb_doc_export.py`)**:
   - Integer sort (`_case_num_key`) in `api_case_list` (`C1000 > C999`) and exact `-` delimiter in `_find_case_file` (`C100` vs `C1000`).
   - Clean `DOCUMENTATION` cover kicker, `Technical specification and architecture reference` subtitle, and removal of `Source tickets:` noise from formal TELL PDF/HTML exports.
