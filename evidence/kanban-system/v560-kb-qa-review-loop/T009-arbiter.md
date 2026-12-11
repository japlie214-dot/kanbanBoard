# T009 Arbiter Report - kb-qa-arbiter: automated tie-breaker replaces human review

Ticket: kanban-system/v560-kb-qa-review-loop/T009
Arbiter: kb-qa-arbiter (arbiter round after kb-qa round 3, Case C210)
Rules: QA.md sha256:1ea6f4b72041 (no QA.md edits by this ticket, none since last audit)
Code audited: commit 193b130 (release v5.6.1)

## Arbiter Decision

Decision: approve.

The only open blocking finding is F9 (P1, arbiter-gate): kb_crud.api_retire moved a parked or
escalated ticket to backlog and kept human_required/arbiter_required, so a worker could rework
it and have kb-qa certify it with no arbiter or person decision. Commit 193b130 adds
kb_crud._refuse_if_parked (kb_crud.py:187-191), which raises PermissionError when
arbiter_required or human_required is true (same truthiness test as kb._flag, kb.py:1984-1985),
and calls it in api_retire (kb_crud.py:213) and api_rehome (kb_crud.py:280) after the read and
before any write, mkdir or unlink. Every retire/rehome entry point (MCP kanban_ticket
mcp_server.py:550/561, viewer.py:491) goes through these two functions; kb.py has no separate
retire path. The gate runs before side effects, as the QA.md House rule requires. I confirmed it
with the shipped test and an independent temp-board probe (below). The work meets its Outcome:
the arbiter decides stalled tickets with approve/final_fixes/rescope/escalate_human, a person
decides only escalated tickets through the viewer, and the rates are tracked in qa_metrics.

kb-qa's finding was correct when raised. It is now fixed, so I withdraw it as resolved, not as
wrong. The advisory P2s do not block.

## Findings Ruled

- F1 (P1, round 1): resolved per kb-qa round 2; not open. kb.py:1282-1291 refuses non-QA moves out of blocked while arbiter_required/human_required.
- F2 (P1, round 1): resolved per kb-qa round 2; not open. Covered by test_pluto_refused_move_leaves_no_followups_or_trim.
- F3 (P1, round 1): resolved per kb-qa round 2; not open. The arbiter no longer ticks plan boxes; A1 stays unticked and is recorded as acceptance_verified.
- F4 (P2, round 1): resolved; arbiter tests set KANBAN_QA_SECRET='' and KANBAN_QA_SECRET_FILE to a temp path (tests/test_v560_qa_arbiter.py:41-42).
- F5 (P2, round 1) and F8 (P2, round 2): upheld as advisory, not blocking. The arbiter key is not rotated per use. kb-qa's own key behaves the same way already, so a follow-up should change both keys together, not this ticket alone.
- F6 (P1, round 2): resolved per kb-qa round 3 for move/CLI/viewer. The retire path that kb-qa found still open is F9, now fixed.
- F7 (P1, round 2): resolved per kb-qa round 3 (kb.py:2524-2530); test_pluto_negated_acceptance_verdicts_refused covers 6 negated or wrong-id lines.
- F9 (P1, round 3): withdrawn as fixed. kb_crud._refuse_if_parked is called by api_retire and api_rehome before any write. Verified by test_pluto_retire_and_rehome_refused_while_parked and my own probe. Retire and rehome are refused for both flags, for True, 'True' and ' TRUE ' values, and leave the ticket bytes unchanged with no rehome target created. Unflagged blocked tickets can still be retired and rehomed.
- F10 (P2, round 3): resolved. viewer.py:460-463 passes a dialog line that matches each decision (DONE / BUILD / BACKLOG) to confirm_human_approval_os.
- F11 (P2, round 3): upheld as advisory, not blocking. api_human_decide clears the flags in a second lock after api_move (kb.py:2604-2615). Only a crash between the two writes exposes it. Folding both writes into one would be hardening for later.

## Prove Re-run

Run from the repo root on the working tree (T004's unfinished untracked files are present and are not part of T009):

```
$ python -m pytest tests/test_v560_qa_arbiter.py -q
......................                                                   [100%]
22 passed in 7.57s

$ python -m pytest tests -q --deselect tests/test_v560_qa_outcomes.py
278 passed, 2 skipped, 10 deselected in 46.68s

$ python -m pytest tests -q          (literal Prove, working tree)
8 failed, 280 passed, 2 skipped in 61.44s
all 8 failures are tests/test_v560_qa_outcomes.py::OutcomeFlowTests::* (untracked T004 file,
TypeError: api_qa_reject() got an unexpected keyword argument 'rulings'); no T009 test fails
```

To check the literal Prove against exactly what T009 shipped, I exported commit 193b130 with git archive into a temporary folder named kanbanBoard. The folder name matters because test_v510_epics checks the guard's kanbanboard/board path pattern; a first export into a folder with another name tripped that one test for that reason alone. Results:

```
$ python -m pytest tests -q -p no:cacheprovider
278 passed, 2 skipped in 58.91s
$ python -m pytest tests/test_v560_qa_arbiter.py -q -p no:cacheprovider
22 passed in 5.92s
```

F9 probe (temp board with KANBAN_WORKSPACE_ROOT, KANBAN_QA_SECRET='' and KANBAN_QA_SECRET_FILE pointing into the temp dir; ticket frontmatter set to blocked plus the flag):

```
T001 ['human_required'] True retire refused: Cannot retire a ticket with human_required: only a person (viewer Decide button) decides it.
T001 ['human_required'] True rehome refused: Cannot rehome a ticket with human_required: only a person (viewer Decide button) decides it.
T001 bytes unchanged: True | rehome target absent: True
T002 ['arbiter_required'] True retire refused: Cannot retire a ticket with arbiter_required: only kb-qa-arbiter decides it.
T002 ['arbiter_required'] True rehome refused: Cannot rehome a ticket with arbiter_required: only kb-qa-arbiter decides it.
T002 bytes unchanged: True | rehome target absent: True
T003 ['human_required'] 'True' retire refused / rehome refused; bytes unchanged: True
T004 ['human_required'] ' TRUE ' retire refused / rehome refused; bytes unchanged: True
T005 control retire: backlog
T006 control rehome: demo/other/T006
```

## Acceptance Checks

A1: PASS - ran python -m pytest tests/test_v560_qa_arbiter.py -q (22 passed): trigger, role checks, each decision, final_fixes scope, escalation, guard, metrics, worker cannot unpark, person-only path (API + viewer endpoint), refused move leaves no state, negated verdicts refused, retire/rehome refused while parked; full suite on commit 193b130 gives 278 passed, 2 skipped
