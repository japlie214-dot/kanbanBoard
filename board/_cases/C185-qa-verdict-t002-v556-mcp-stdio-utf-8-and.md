---
id: C185
title: QA verdict T002 v556 MCP stdio UTF-8 and atomic writes
kind: qa
author: kb-qa
created_at: "2026-12-11T01:52:51Z"
updated_at: "2026-12-11T01:52:51Z"
tickets:
  - "kanban-system/v556-mcp-stdio-utf8/T002"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v556-mcp-stdio-utf8"
ticket_titles_json: "{\"kanban-system/v556-mcp-stdio-utf8/T002\": \"MCP server stdio is UTF-8 and ticket writes are atomic (non-ASCII input was mojibake and could empty a ticket)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T01:52:51Z)
## Ponytail Diff
- kb_fs.atomic_write_text encodes first, writes a same-dir temp file, then os.replace. Newline behaviour matches Path.write_text (os.linesep by default, newline="\n" passthrough) at all 21 converted call sites.
- mcp_server.py main() reconfigures stdin (utf-8, errors=replace) and stdout (utf-8) before the loop. Version 5.5.6 consistent in mcp_server.py, both plugin.json files, marketplace.json, and dist (kb_fs.py included, 129 entries).
- Not converted in listed modules: kb.py:1168 and 1179 (api_init project/epic, ASCII content, created only when absent), kb.py:229 (nonce), kb_crud.py:356, kb_cases.py:398 (markers), kb_identity.py:468 (identity, out of scope). Advisory only.

## Testing Ladder
- unit: pytest tests/test_v556_mcp_stdio_utf8.py -> 6 passed. PASS
- integration: pytest tests -> 167 passed. PASS
- component: MCP kanban_update with lone surrogate -> error, ticket intact. PASS
- e2e: real mcp_server.py subprocess under cp1252 (test driver). Installed plugin still 5.5.5, so no installed smoke: n/a with reason.
- claude plugin validate . -> passed with warnings (LICENSE_MISSING, predates this ticket).

## Positive + Pluto Witness
- Positive: non-ASCII round trip under cp1252 stored intact; UTF-8 console still works; newline test passes.
- Pluto negative: invalid UTF-8 input line does not stop the server (id 10 still answered); encode failure leaves old file bytes unchanged and no temp file; surrogate update returns error and keeps ticket.
- Mandatory A1 checkpoint met (round-trip under cp1252, failed write keeps old ticket, full suite passes).

## Advisory Notes (P2, not blocking)
1. Follow-up: kb_identity.py:468 still truncates before encoding user text (same failure mode as the 5.5.5 incident); api_init project/epic writes not atomic.
2. POSIX: mkstemp gives 0600 mode to board files. No effect on Windows.
3. Windows: os.replace can raise PermissionError while a reader holds a ticket open; old file stays intact, error surfaces to caller.
4. Style: import kb_fs placed before other imports in kb.py, kb_crud.py, kb_epic.py, kb_cases.py.

## Verdict: PASS
Evidence: evidence/kanban-system/v556-mcp-stdio-utf8/T002-qa.md
