---
id: C207
title: "QA round 1 - T009 kb-qa-arbiter: FAIL"
kind: qa
author: kb-qa
created_at: "2026-12-11T06:00:53Z"
updated_at: "2026-12-11T06:00:53Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T009"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T009\": \"kb-qa-arbiter: automated tie-breaker replaces human review\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:00:53Z)
## Ponytail Diff
Raw diff read first (kb.py, mcp_server.py, kb_qa_otp.py, hooks/guard.py, tests). Role separation and the new reject refusals are sound. Three state-machine gaps found (F1-F3).

## Testing Ladder
- unit: n/a for this ticket (the logic is in kb.py API functions covered by the arbiter tests).
- integration: `python -m pytest tests/test_v560_qa_arbiter.py -q` -> 16 passed. `python -m pytest tests -q` -> 272 passed, 2 skipped.
- component: temp-board probe (temp dirs, passkey and secret env pointed at missing temp paths) confirmed F1 and F2.
- e2e: n/a: <no live MCP run; cross-role refusals covered by test_mcp_refuses_cross_role_actions>

## Positive + Pluto Witness
- Positive: cap parks blocked + arbiter_required, approve/final_fixes/rescope/escalate paths pass their tests.
- Pluto F1: worker blocked -> build accepted with arbiter_required still true (kb.py:57-63, 1280-1288).
- Pluto F2: refused rescope (simulated move-gate refusal) left ticket count 1 -> 2, Outcome trimmed, nonce usable (kb.py:2525-2541).
- Pluto F3: approve evidence containing only the checkpoint id and "ok" ticks A1 and certifies (tests/test_v560_qa_arbiter.py:75-79, 107-117).

## Advisory Notes
- F4 (P2): tests do not isolate KANBAN_QA_SECRET_FILE; approve path reads the real ~/.kanban/.qa_secret.
- F5 (P2): arbiter key is not rotated after arbitrate.

Verdict: FAIL. Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T009-qa.md (QA.md sha256:1ea6f4b72041).
