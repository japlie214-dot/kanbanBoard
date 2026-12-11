---
id: C215
title: "QA round 1 for T004: worker outcomes per finding - FAIL"
kind: qa
author: kb-qa
created_at: "2026-12-11T07:40:37Z"
updated_at: "2026-12-11T07:40:37Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T004"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T004\": \"Worker records an outcome for every QA finding\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T07:40:37Z)
## Ponytail Diff
- kb_qa_outcomes.py is pure and small. The verify gate (kb.py:1355-1366) covers build->verify and blocked->verify alike; force does not bypass it.
- finding_outcomes is validated before any write (kb.py:1561-1566). Refused answers write no history (test_pluto_outcome_validation).
- Rulings are validated before the nonce burn and before any file write in approve and reject.

## Testing Ladder
- unit: tests/test_v560_qa_outcomes.py -> 10 passed.
- integration: python -m pytest tests -q -> 288 passed, 2 skipped.
- component: n/a: the outcome flow is exercised through api_* calls on a temp board in the tests.
- e2e: temp-board probes (script not kept): arbiter cycle x3, answer on build ticket, backlog checkpoint. Results below.

## Positive + Pluto Witness
- Positive: gate refuses unanswered F1/F2, accepts after answers (test_gate_refuses_unanswered_then_accepts). Disputes shown first with the finding; approve needs rulings.
- Pluto witness F1 (P1, correctness) kb.py:1596-1599: the second-dispute trigger parks, the arbiter final_fixes, the worker re-disputes, and it parks again. Observed 3 cycles; no round counter moves; escalate_human refused each time because final_fixes_failed is never set (kb.py:2334). Fix: when a worker re-disputes a finding listed in a final_fixes round, set final_fixes_failed (or cap second-dispute parks per ticket) so the loop ends and escalate_human is reachable.
- Pluto witness F2 (P1, standards) kb.py:1586-1601: worker moved the ticket to backlog, then checkpoint with finding_outcomes disputed F1 raised "Cannot park a 'backlog' ticket for the arbiter" AFTER the finding_outcomes history event was written. House rule: a gate that rejects input runs before any side effect. Fix: check the park eligibility before writing, or record the reason without raising.

## Advisory Notes
- P2 kb_qa_outcomes.py:124-131: previously_upheld keys on bare ids across all verdicts; ids are reused across rounds, so a new F1 later can park a ticket wrongly. Consider scoping by round.
- P2 kb_qa_outcomes.py:153-156: each re-answer counts as a new answer in metrics (probe: F1 answered 4 times counted 4). Consider counting the last outcome per finding per round.
- P2 kb.py _checkpoint_core: no status gate, so finding_outcomes can land on backlog/blocked/done tickets.
- Judgement on the rulings instruction: the code enforces rulings (validate_rulings refuses a missing or partial ruling set), so kb-qa cannot skip a ruling even without the templates/kb-qa.md line. The worker_outcomes.instruction is enough for now; the human-edited template line is still advisable.

Verdict: FAIL (2 P1, both kb.py). Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T004-qa.md. QA.md sha256:1ea6f4b72041.
