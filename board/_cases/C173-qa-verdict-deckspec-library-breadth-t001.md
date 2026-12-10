---
id: C173
title: "QA verdict: deckspec/library-breadth/T001"
kind: qa
author: kb-qa
created_at: "2026-12-10T02:39:41Z"
updated_at: "2026-12-10T02:39:41Z"
tickets:
  - "deckspec/library-breadth/T001"
projects:
  - "deckspec"
epics:
  - "deckspec/library-breadth"
ticket_titles_json: "{\"deckspec/library-breadth/T001\": \"Write the curation standard and grow the library to 12-15 looks\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T02:39:41Z)
## Ponytail Diff
- Scope matches ticket: library looks, references/curation.md, gallery.html, scripts. No out-of-scope edits seen in the git status snapshot (repo is untracked, so reviewed by file inspection).
- curation.md (18 lines) states the earn-a-place criteria, what each sample ships with, and pruning. Concise, no slop.

## Testing Ladder
- unit: n/a: no unit-level code under test beyond scripts/check-library.py.
- integration: `python -X utf8 scripts/check-library.py` -> "12 looks, 3 storylines, 0 problem(s)", exit 0. `python -X utf8 scripts/build-gallery.py` -> "gallery.html: 12 looks", exit 0. `grep -c "<article>" gallery.html` -> 12. index.md lists all seven new looks.
- component: `powershell -ExecutionPolicy Bypass -File scripts/render-thumbs.ps1` -> "Rendered 12 look(s)", exit 0; all 12 thumb.png present.
- e2e: n/a: static library and gallery page; thumbnails visually inspected (lab-notes, town-hall) as the rendered output.

## Positive + Pluto Witness
- Positive: 12 looks each have sample-deck.html (7 slides), character.md, thumb.png. Sample decks contain no <script> and no http(s) URLs (grep count 0 for all 12). Names are fictional (Tallyfold, Halvard Labs, Pebblework, all marked fictional).
- Seven new looks have distinct temperaments in their character.md: Signal Pitch (customer-centred sales pitch), Ledger (calm, exact investor update), Chartroom (chart-led data report), Field Guide (step-by-step training), Town Hall (sparse, people-first all-hands), Lab Notes (uncertainty-first research readout), Gallery Mono (image-led portfolio).
- Figure spot-checks, ledger sample: runway = cash / monthly burn (10,890/495 = 22.0; 11,280/540 = 20.9; 12,900/610 = 21.1) matches 22/21/21 months; burn -8% (495 vs 540); revenue +78% (2,470 vs 1,390); gross profit 960 and 1,830 (+91%) and operating loss (2,170) and (2,000) reconcile with payroll and other costs; -8% operating loss change; July 2029 runway end consistent with 22 months from Sep 2027. Minor: the ARR bridge (new logos 0.9 + expansion 0.7) is not tied to a stated period, so it cannot be fully reconciled with the Q2 to Q3 ARR move; advisory only.
- Figure spot-checks, lab-notes sample: difference 11.6 - 11.8 = -0.2 pts, CI -0.5 to +0.1 includes zero, matching the "same within half a point" headline; complaints 2.8 vs 4.2 = -33%, matching "fell by a third"; subgroup midpoints equal the stated differences; n and pre-registration dates are consistent.
- Negative witness (from ticket T2 log, re-checked by the check-library run above): completeness check reports 0 problems on the current tree, so the ticket's planted-missing-thumb witness is not repeated here; the ticket log records exit 1 for an unindexed look folder. Accepted as recorded evidence.

## Advisory Notes
- ledger ARR bridge period is unlabeled (see above). Consider adding the period to the slide.
- Gallery and check outputs are as expected; no leaked render processes observed from render-thumbs.ps1.

## Verdict: PASS
