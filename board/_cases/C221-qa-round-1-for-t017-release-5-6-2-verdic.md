---
id: C221
title: "QA round 1 for T017: release 5.6.2 verdict"
kind: qa
author: kb-qa
created_at: "2026-12-11T08:23:17Z"
updated_at: "2026-12-11T08:23:17Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T017"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T017\": \"Release 5.6.2: worker outcomes, board document hints, hardening\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T08:23:17Z)
## Ponytail Diff
- Version bump 5.6.1 -> 5.6.2 is complete in the six version files; no tracked release string still says 5.6.1. Older test files keep 5.6.1 only in their accepted-version allow-lists (correct).
- Stage list (48 paths) matches git status minus the documented exclusions. Modules kb_doc_hints.py, kb_qa_outcomes.py and kb_qa_rules.py are staged or tracked and shipped (package.py and dist).

## Testing Ladder
- unit/integration: python -m pytest tests -q -> 306 passed, 2 skipped. PASS
- component: n/a (version and packaging release; behaviour certified in T004/T011/T016)
- e2e: n/a (claude plugin validate used as packaged-artifact check)
- claude plugin validate . -> passed with the known CLAUDE.md warning. PASS

## Positive + Pluto Witness
- Positive: dist/kanbanBoard.plugin reports 5.6.2 in both plugin.json members and SERVER_VERSION 5.6.2; suite green.
- Witness: secret/home-path scan over the 48 staged files and 136 dist members. No passkey literal and no literal profile name. Matches are advisory only (see below).

## Advisory Notes (P2, none blocks)
- Staged board files T016.md:58, the T016 history jsonl lines 3-4 and C219 case line 27 carry profile-path shapes (placeholder segment or one-character segment, not the real profile name). Consider scrubbing before the commit.
- GitHub repository owner handle appears in marketplace.json and README (pre-existing at HEAD, public identity).
- Dist test fixtures from earlier releases contain profile-path examples and a fixture named secret (value is not the passkey).

Verdict: PASS
Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T017-qa.md
