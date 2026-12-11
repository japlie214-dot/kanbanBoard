---
id: C192
title: "QA round 1 on T001: structured findings - FAIL (F1 P1)"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:28:26Z"
updated_at: "2026-12-11T03:28:26Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T001\": \"Structured QA findings in kanban_qa approve/reject\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:28:26Z)
## Ponytail Diff
Raw diff reviewed (kb.py, kb_history.py, kb_qa_metrics.py, mcp_server.py, new kb_qa_findings.py). Change is small and no validation was removed.

## Testing Ladder
- unit: tests/test_v560_qa_findings.py -> 11 passed
- integration: pytest tests -> 200 passed, 1 skipped
- component: n/a (MCP seam covered by test_mcp_passes_findings_and_reports_round)
- e2e: n/a (no live server run)

## Positive + Pluto Witness
- Positive: reject round 1 -> verify -> approve round 2 records (1, reject), (2, approve), table and qa_round. Passes.
- Pluto: P2-only reject refused with nonce intact; blocking approve refused; approve missing F2 id refused.
- Gap: a worker move verify -> blocked without agent_id is not tested and is misattributed (F1).

## Findings
- F1 | P1 | correctness | kb.py:1348-1352, kb_qa_findings.py:139-143: a worker verify -> blocked without agent_id is recorded with actor kb-qa (owner stays kb-qa), so qa_round increments and metrics count a reject. Fix: next_round counts only entries with a verdict key; add a test.
- F2 | P2 | correctness | kb.py ~1981-1993, ~2050-2058: round table written after the move and nonce burn, in a separate lock section.
- F3 | P2 | standards (pre-existing) | kb.py:2020-2056: _uncheck_mandatory_acceptance writes outside board_lock, before api_move.
- F4 | P2 | standards | kb_qa_findings.py:124-130: CR not escaped in table cells.
- F5 | P2 | advisory: next_round and nonce check run outside the lock (TOCTOU).

## Advisory Notes
F2 to F5 are advisory. Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T001-qa.md

Verdict: FAIL
