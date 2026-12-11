---
id: C212
title: "QA round 1 PASS: T015 release 5.6.1 readiness"
kind: qa
author: kb-qa
created_at: "2026-12-11T06:48:42Z"
updated_at: "2026-12-11T06:48:42Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T015"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T015\": \"Release v5.6.1: kb-qa-arbiter and person-only decisions\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:48:42Z)
## Ponytail Diff
- Scope is release prep only: version strings, test tuples, dist archive, release notes, stage list. No code logic changed in this ticket.
- Retire/rehome fix present: kb_crud.py:187 _refuse_if_parked, called at kb_crud.py:213 (retire) and kb_crud.py:280 (rehome), both before any write.
- Archive matches tree for guard.py, kb.py, kb_crud.py, viewer.py, board.js, kb-qa-arbiter.md (sha256 prefix compare). kb_qa_outcomes.py and tests/test_v560_qa_outcomes.py absent.

## Testing Ladder
- unit: n/a: release prep; the suite covers the units.
- integration: python -m pytest tests -q --deselect tests/test_v560_qa_outcomes.py -> 278 passed, 2 skipped, 10 deselected.
- component: claude plugin validate . -> passes with warnings (CLAUDE.md root; LICENSE advisory).
- e2e: n/a: no new live seam in this ticket; the fix test exercises api_retire and api_rehome directly.

## Positive + Pluto Witness
- Positive: version 5.6.1 in all listed shipped strings; viewer 4 places; marketplace ref v5.6.1; dist contains templates/kb-qa-arbiter.md.
- Witness: test_pluto_retire_and_rehome_refused_while_parked -> PermissionError for retire and rehome on a parked ticket, file bytes unchanged. Passes (1 passed).
- Witness: staged list and dist archive scanned for profile path and secret-shaped literals: no hits. Template holds only the placeholder.

## Advisory Notes
- F1 P2 (pre-existing): no LICENSE file and no license key in plugin.json.
- F2 P2 (pre-existing): CLAUDE.md at plugin root is not loaded as project context.
- F3 P2: stage list includes the T004 ticket file (unfinished work state).

Verdict: PASS
