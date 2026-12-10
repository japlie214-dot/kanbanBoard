---
id: C029
title: "QA verdict T024: FAIL"
kind: qa
author: kb-qa
created_at: "2026-11-30T09:45:08Z"
updated_at: "2026-11-30T09:45:08Z"
tickets:
  - "memberberries/release/T024"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T024\": \"Record user sign-off for deliberate departures from the Phase 1-4 plans\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T09:45:08Z)
## Ponytail Diff
Docs-only. wiki/Phase-Coverage.md +11/-0: one approval sentence, a second table header, rows 20-25. No code or version change. Row 5 not corrected.

## Testing Ladder
unit n/a, integration n/a, component n/a, e2e n/a (documentation-only). Ledger and code-fact greps run; ticket reads for T026 (backlog, matches row 22) and T029 (done).

## Positive + Pluto Witness
Positive: rows 1-19 each carry a decision; row 17 -> T029 done.
Witness: ledger requirement rows at lines 17, 23 and 26 are marked Open or Partial ("are open") with no ticket citation and no approval. Retirement step 2 ("every open requirement tested or approved") is not met, so the evidence claim "step 2 now met" is false and mandatory T1 ("every requirement Built, ticketed or approved") is not demonstrated.

## Advisory Notes
- Drop "confirms rows 1 to 19 as built" from the approval sentence; the user approved departures, not build status.
- Evidence T1 checkpoint covers departure rows only; say so or extend it to the requirement table.

## Verdict: FAIL
Fix: cite a ticket or an approved disposition for each Open/Partial requirement row (lines 17, 23, 26), correct the "step 2 met" claim in the evidence file, and reword the approval sentence. Re-submit for QA.
