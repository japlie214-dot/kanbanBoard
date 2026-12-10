---
id: C169
title: "QA verdict T001: FAIL (P1, Prove grep not CLEAN)"
kind: qa
author: kb-qa
created_at: "2026-12-10T02:36:23Z"
updated_at: "2026-12-10T02:36:23Z"
tickets:
  - "deckspec/sample-library/T001"
projects:
  - "deckspec"
epics:
  - "deckspec/sample-library"
ticket_titles_json: "{\"deckspec/sample-library/T001\": \"Re-centre the skill on browse, recommend, draw inspiration; add tagged library index\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T02:36:23Z)
## Ponytail Diff
- git status shows the whole repo as untracked (no commits yet), so `git diff` is unavailable; audited the listed files directly.
- skills/deckspec/SKILL.md (62 lines): browse, recommend (best fit + contrast, thumbnails, one-line reasons, both libraries), draw inspiration, build, review. Each step has a Done-when. No px/pt measurements, no builder overrides. Positive targets used throughout. Meets the writing-for-agents bar.
- library/index.md tags all 12 looks (mood, density, audience, occasions) and all 3 storylines (shape, density, audience, occasions). Storylines live in library/storylines/. Old references/storyline/examples.md is gone.

## Testing Ladder
- unit: n/a: no code under test; check-library is the unit-level check. `python -X utf8 scripts/check-library.py` -> 12 looks, 3 storylines, 0 problem(s), exit 0. PASS.
- integration: `claude plugin validate --strict .` -> Validation passed (only a non-blocking ICON_MISSING directory warning). PASS.
- pointer loop over SKILL.md and references/*.md -> no MISSING. PASS.
- Prove line 3 grep, run from repo root as written: FAIL. It prints hits in docs/deckspec_spec.md:143 (v0.5 changelog prose naming removed files) and docs/deckspec_spec.v0.1-draft.md:88-241 (historical draft). Expected CLEAN. Re-run scoped to skills/ evals/ README.md CHANGELOG.md returns CLEAN.
- component / e2e: n/a: markdown skill with no UI or runtime surface; eval graders not executed.

## Positive + Pluto Witness
- Positive: check-library and validate pass; pointers resolve; SKILL.md satisfies Outcome.
- Witness (negative): T2 (unindexed look folder must fail) not re-run in this audit; the execution log records exit 1 with the planted folder. Not independently re-verified.

## Advisory Notes
- Execution log T1 says the measurement grep's "only hit is prose 'asks for' in board-qbr.md". That does not match the command's actual output. The log should be corrected.
- Prove block structure is broken: a stray heading and a dangling fence sit between the bash block and the "Expected" lines.

## Verdict: FAIL
Reject to build (P1): the Prove command does not return CLEAN as written. Minimal fix: scope the Prove grep to `skills/deckspec` (and `evals`/`README.md`/`CHANGELOG.md` if wanted), or reword the two docs/ hits. Then correct the T1 log line and the Prove fence structure. The Outcome itself is substantively met.
