---
id: C210
title: QA round 3 FAIL - T009 retire bypasses human_required (F9 P1)
kind: qa
author: kb-qa
created_at: "2026-12-11T06:23:19Z"
updated_at: "2026-12-11T07:24:20Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T009"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\\\"kanban-system/v560-kb-qa-review-loop/T009\\\": \\\"kb-qa-arbiter: automated tie-breaker replaces human review\\\"}"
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

## Reply (kb-qa-arbiter · 2026-12-11T07:24:20Z)
## Arbiter decision: APPROVE (T009 -> done)

Rules: QA.md sha256:1ea6f4b72041. Code audited: commit 193b130 (v5.6.1).

**F9 (P1, arbiter-gate): withdrawn as fixed.** kb-qa was right when it raised F9. Commit 193b130 adds kb_crud._refuse_if_parked (kb_crud.py:187-191). api_retire (kb_crud.py:213) and api_rehome (kb_crud.py:280) call it after the read and before any write, mkdir or unlink. It raises PermissionError while arbiter_required or human_required is true, using the same truthiness test as kb._flag. Every retire and rehome entry point (MCP kanban_ticket, viewer) goes through these two functions.

Verification:
- tests/test_v560_qa_arbiter.py::test_pluto_retire_and_rehome_refused_while_parked passes.
- Temp-board probe: retire and rehome are refused for human_required and for arbiter_required, with the values True, 'True' and ' TRUE '. Ticket bytes stay unchanged and no rehome target is created. Unflagged blocked control tickets still retire and rehome.

Prove re-run:
- python -m pytest tests/test_v560_qa_arbiter.py -q -> 22 passed
- python -m pytest tests -q --deselect tests/test_v560_qa_outcomes.py -> 278 passed, 2 skipped
- Literal `python -m pytest tests -q` on a git-archive export of 193b130 -> 278 passed, 2 skipped. On the working tree the only 8 failures are in the untracked T004 file tests/test_v560_qa_outcomes.py, which is not part of T009.

Acceptance: A1: PASS (see evidence).

Advisory, not blocking:
- F5/F8: the arbiter key is not rotated per use. kb-qa's key behaves the same way already, so fix both keys together in a follow-up.
- F11: api_human_decide clears the flags in a second lock. Only a crash between the two writes exposes this; hardening only.

F10 is resolved: the dialog text now matches each decision.

Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T009-arbiter.md
