---
id: C210
title: QA round 3 FAIL - T009 retire bypasses human_required (F9 P1)
kind: qa
author: kb-qa
created_at: "2026-12-11T06:23:19Z"
updated_at: "2026-12-11T06:23:19Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T009"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T009\": \"kb-qa-arbiter: automated tie-breaker replaces human review\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:23:19Z)
## Ponytail Diff
- Changed since round 2: kb.py, hooks/guard.py, resources/board.js, viewer.py, tests/test_v560_qa_arbiter.py, dist.
- F6 (force path) closed for kb.api_move, the CLI and MCP kanban_move. F7 (negated verdicts) closed: kb.py:2524-2530.
- New P1 F9: kb_crud.py:203-208 (api_retire) sets status to backlog and keeps human_required. A worker retires the escalated ticket, reworks it to verify, and kb-qa approve certifies it (kb.py:2227, flags cleared at kb.py:2254-2257). No person decides.

## Testing Ladder
- unit: `python -m pytest tests/test_v560_qa_arbiter.py -q` -> 21 passed.
- integration: `python -m pytest tests -q --deselect tests/test_v560_qa_outcomes.py` -> 277 passed, 2 skipped.
- component: temp-board probe (outside the repo, KANBAN_TEST_AUTO_CONFIRM=1): retire on an escalated ticket -> backlog with human_required=true; worker build -> verify ok.
- e2e: n/a: the MCP path is covered by the probe through the API it calls (kb_crud.api_retire); no live viewer run.

## Positive + Pluto Witness
- Positive: person path (api_human_decide, viewer POST with wrong CSRF 403 and auto-confirm 200) passes.
- Witness: a worker's force move on a human_required ticket is refused. Retire of the same ticket is NOT refused: the gap.

## Advisory Notes
- F10 (P2): viewer.py:60-70 OS dialog says "Approve ... to DONE?" for build and backlog decisions too.
- F11 (P2): kb.py:2607-2615 clears human_required in a second lock after api_move.
- F8 (P2, unchanged): arbiter key not rotated per use.

Intent: partly. The diff matches Outcome for api_move, the viewer and the arbiter, but api_retire leaves an escalated ticket that a person has not decided, so the person can be skipped.

Verdict: FAIL
Fix: api_retire refuses tickets with human_required or arbiter_required (or they must go through the person/arbiter path), plus a test that retires an escalated ticket and expects PermissionError with no file change.
Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T009-qa.md
