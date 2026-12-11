---
id: C194
title: "QA round 1 on T013: reserved kb-qa actor, history warning, locked uncheck"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:43:24Z"
updated_at: "2026-12-11T03:43:24Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T013"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T013\": \"Harden QA history: reserved kb-qa actor, no silent history loss, uncheck under lock\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:43:24Z)
## Ponytail Diff
- Reserved check at kb.py:1213 (RESERVED_QA_AGENTS at kb.py:45), before any state change. Owner-based kb-qa actor nulled at kb.py:1358.
- History failure now yields history_warning plus stderr (kb.py:1379-1380, 1387-1388); shown at mcp_server.py:364-365 and 599-600.
- _uncheck_mandatory_acceptance takes board_lock (kb.py:2035). Not nested with api_move or _record_qa_round.
- Caller check: no product caller passes agent_id kb-qa without caller_is_qa. Hook, viewer, and scripts do not call api_move.

## Testing Ladder
- unit: tests/test_v560_qa_history_hardening.py -> 6 passed.
- integration: pytest tests -> 209 passed, 1 skipped.
- component: n/a (no UI). e2e: n/a (installed 5.5.8 does not carry the change).

## Positive + Pluto Witness
- Positive: normal move has no warning; uncheck under lock returns 1; worker move logged as worker.
- Negative: kb-qa, KB-QA, ' kb-qa-arbiter ' refused with PermissionError and no history; MCP refusal is an error; forged QA rejection impossible from work mode; history write failure reported via API and MCP.

## Advisory Notes
- F1 (P2) CLI kb move shows the warning only on stderr (kb.py:2496).
- F2 (P2) board_lock is not re-entrant (kb.py:169-200); nothing nests today.
- F3 (P2) api_qa_reject unchecks before api_move (kb.py:2070); ordering predates T013.
- F4 (P2) history-failure test does not assert the stderr line.

Verdict: PASS. Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T013-qa.md
