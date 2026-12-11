---
id: C197
title: "QA round 2 on T008: budget not met, approve pin race"
kind: qa
author: kb-qa
created_at: "2026-12-11T04:30:04Z"
updated_at: "2026-12-11T04:30:04Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T008"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T008\": \"Board-level QA.md injected into every kb-qa audit\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T04:30:04Z)
## Ponytail Diff
Raw diff reviewed first. Round-1 F1 (concurrent lost updates, kb.py:1811) and F2 (reserved actor, kb.py:1801-1802, mcp_server.py:665-668) are resolved. F4 pin is in place (kb.py:1981, 2076-2088).

## Testing Ladder
- unit: python -m pytest tests/test_v560_qa_rules.py -q -> 16 passed
- integration: python -m pytest tests -q -> 238 passed, 1 skipped
- e2e probe: one edit() with 30 replacement pairs on a temp board -> edits_for_audit list is 25,816 chars against AUDIT_LIST_BUDGET 16,384 (kb_qa_rules.py:184-194)

## Positive + Pluto Witness
Positive: concurrency, reserved actor, dead/backlog ticket, mid-audit blocks all pass.
Witness: the 25,816-char single-entry list above. The suite has no single-entry budget case.

## Advisory Notes
- F5 (P2): kb.py:2076-2083 pin check runs outside board_lock, so a QA.md edit can land before the move to done.

## Findings
- F3 (P1): kb_qa_rules.py:184-194 per-list 16 KB budget not enforced for a single large entry. Fix: cap the edits list inside the entry with edits_omitted, add a single-entry test.
- F5 (P2): kb.py:2076-2083 take the lock around the pin check and move.

Verdict: FAIL
Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T008-qa.md (QA.md sha256:1ea6f4b72041)
