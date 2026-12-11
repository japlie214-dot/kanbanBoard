---
name: v560-kb-qa-review-loop
state: active
summary: kb-qa 5.6: an automated, measured review loop - structured findings, worker outcomes, delta re-review, a board-level QA.md notebook and an automated arbiter instead of a human, gated on QA metrics.
repo: .
---

# kb-qa v5.6 - automated, measured review loop

Full plan: `docs/plans/kb-qa-v5.6.md` (in the kanbanBoard repo). Source of the ideas: Anthropic's Code Review video (youtu.be/ghg9q7ptPtg).

## Vision
- No human in the normal loop; a person only when the arbiter deadlocks, and that rate is tracked.
- A quality floor automation can never relax (Prove passes, no open P0/P1, security always P0/P1, intent and scope match, tests still test).
- Every verdict is data; every change to the loop is measured against a baseline.

## Tickets
| Ticket | Change | Release |
|---|---|---|
| T002 | QA metrics baseline (`kb_qa_metrics.py`, `kanban_board view=qa_metrics`, `/api/qa-metrics`) | 5.6.0 |
| T001 | Structured findings on approve/reject | 5.6.0 |
| T008 | Board-level `QA.md` (House rules, Builder notes, Reviewer notes), injected by `kanban_qa start`, edited by any agent via `qa_rules_edit` with an attributed log | 5.6.0 |
| T011 | Teach agents when to write project.md / epic.md / QA.md: one skill section + prompts in tool responses + lint | 5.6.0 |
| T003 | Delta re-review, pattern sweep, round cap -> arbiter | 5.6.0 |
| T004 | Worker outcome per finding; disputes ruled on with evidence | 5.6.0 |
| T009 | `kb-qa-arbiter` (stronger model) decides stalled tickets: approve, final_fixes, rescope, escalate_human | 5.6.0 |
| T007 | Release gate against the baseline; ship 5.6.0 | 5.6.0 |
| T010 | Eval runner on seeded bug cases (`claude -p --agent kb-qa`) | 5.6.x |
| T006 | Finder/verifier split for large diffs, only if the eval shows it helps | 5.6.x |
| T005 | Retired: REVIEW.md per repo, replaced by T008 | - |

## Constraints
- Guard, passkey and nonce unchanged; only `kb-qa` and `kb-qa-arbiter` certify.
- Claude Code subagents may not be able to start subagents (checked first in T006).
- Finder fan-out only above a diff-size threshold.
