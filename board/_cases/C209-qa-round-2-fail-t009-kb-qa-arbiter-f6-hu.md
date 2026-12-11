---
id: C209
title: QA round 2 FAIL - T009 kb-qa-arbiter (F6 human_required bypass, F7 negated verdict)
kind: qa
author: kb-qa
created_at: "2026-12-11T06:13:42Z"
updated_at: "2026-12-11T06:13:42Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T009"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T009\": \"kb-qa-arbiter: automated tie-breaker replaces human review\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:13:42Z)
## Ponytail Diff
Round-2 changes reviewed in kb.py (api_move 1224-1457, api_qa_arbitrate 2400-2565), templates/kb-qa-arbiter.md, tests/test_v560_qa_arbiter.py, tests/test_v560_qa_rounds.py. Round-1 F1 (no-force unpark), F2 (refused move leaves state), F4 (test isolation) are resolved. F3 box-ticking is resolved; its verdict gate has a hole (F7). F5 carried as advisory F8.

## Testing Ladder
- unit/integration: `python -m pytest tests/test_v560_qa_arbiter.py -q` -> 19 passed.
- full: `python -m pytest tests -q --deselect tests/test_v560_qa_outcomes.py` -> 275 passed, 2 skipped, 10 deselected (T004 files not counted).
- component: n/a: no UI surface.
- e2e: temp-board probe (not in repo) reproduced F6 and F7.

## Positive + Pluto Witness
- Positive: no-force worker unpark refused; refused rescope leaves the ticket byte-identical; approve certifies with per-id verdict lines.
- Witness F6: non-QA kanban_move blocked -> build with force=True and a 10+ character reason succeeds while human_required stays true (kb.py:1286-1290, 1416).
- Witness F7: evidence line `A2: NOT PASS - ...` passes the verdict gate and the arbiter approve reaches done (kb.py:2521-2523).

## Advisory Notes
- F8 (P2): arbiter key not rotated after arbitrate (round-1 F5). Does not block; kb-qa key has the same pre-existing behavior.

Verdict: FAIL (F6, F7 P1). Full evidence: evidence/kanban-system/v560-kb-qa-review-loop/T009-qa.md. QA.md sha256:1ea6f4b72041
