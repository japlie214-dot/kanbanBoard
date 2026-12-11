---
id: C198
title: QA round 3 on T008 - F1 reason field escapes the audit budget
kind: qa
author: kb-qa
created_at: "2026-12-11T04:38:24Z"
updated_at: "2026-12-11T04:38:24Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T008"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T008\": \"Board-level QA.md injected into every kb-qa audit\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T04:38:24Z)
## Ponytail Diff
Raw diff read first (20 files, 632 insertions, 107 deletions). Round-3 changes are small. Snippet budget (kb_qa_rules.py:182-188), in-lock QA.md hash re-check (kb.py:1262-1270, pin passed at kb.py:2147) and the board_lock writable-dir wait (kb.py:180-220) are correct for their scope.

## Testing Ladder
- unit: python -m pytest tests/test_v560_qa_rules.py -q -> 19 passed (round-3 named tests pass; 3 extra runs of the concurrency and access-denied tests, no flakes).
- integration: python -m pytest tests -q -> 241 passed, 1 skipped.
- component: n/a (covered by unit file). e2e: n/a (no live approve; probes run real modules on temp boards).
- Probes: t008_probe.py and t008_budget_probe.py re-run; t008_fidelity_probe.py (40 threads through kb.api_doc: 40/40 kept; board_lock max holders 1); t008_reason_probe.py (new).

## Positive + Pluto Witness
- Positive: 30-pair edit fits budget (9,816 chars, edits_omitted reported). API path keeps 40/40 concurrent notes. QA.md read only, sha256 first 12 = 1ea6f4b72041.
- Pluto witness: a single edit with a 40,000-char reason produces ONE audit entry of 40,357 chars, over AUDIT_LIST_BUDGET 16,384 (kb_qa_rules.py:173 copies reason uncapped; kb_qa_rules.py:107-111 checks only the minimum length).

## Findings
- F1 (P1) kb_qa_rules.py:173 / 107-111: reason is not bounded, so the round-2 F3 budget defect recurs through the reason field. Fix: cap reason in _compact (for example 500 chars with reason_truncated) and refuse overlong reasons in _check_meta; add a 40 KB-reason test.
- F2 (P2, advisory) kb_qa_rules.py:137-165: create/edit have no lock; direct calls lose updates (2 of 40). API seam is fine (kb.py:1837).
- F3 (P2, advisory) actor and ticket checks live only in kb.api_doc (kb.py:1827-1833); module-level edit accepts 'kb-qa' and an unbound ticket.
- F4 (P2, advisory) board_lock now times out (kb.py:45, 10 s) instead of switching to the fallback lock when the board dir is writable; intended.
- F5 (P2, advisory) audit snippets cut at 1500 chars (kb_qa_rules.py:30).

## Advisory Notes
F2 to F5 recorded for follow-up; none blocks.

Verdict: FAIL (reject to build). Full evidence: evidence/kanban-system/v560-kb-qa-review-loop/T008-qa.md
