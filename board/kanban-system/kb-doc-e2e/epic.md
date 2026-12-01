---
project: kanban-system
epic: kb-doc-e2e
status: active
state: active
summary: Fix real E2E kb-doc auto-TELL execution, agy stream-json parsing, cross-process queue locking, and add Web App Logs view.
---

# kb-doc-e2e

Fixes real-world failures discovered after testing live CLI backends (`agy`, `codex`) and UI surfaces:
1. Real `agy.exe --output-format stream-json` extraction (`result.response` & `step_update.text_delta`) + timeout handling.
2. Full attempt/stderr tail diagnostics and cross-process queue locking between `viewer.py` and `mcp_server.py`.
3. First-class `Logs` tab in main Web App + failed/running TELL visibility and manual trigger in `/doc/<project>`.
