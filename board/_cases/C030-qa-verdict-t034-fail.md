---
id: C030
title: "QA verdict T034: FAIL"
kind: qa
author: kb-qa
created_at: "2026-11-30T09:45:08Z"
updated_at: "2026-11-30T09:45:08Z"
tickets:
  - "memberberries/release/T034"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T034\": \"Second departure ledger: agy retrieval, hook latency, Claude CLI, topic slugs, parameter deviations, init\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T09:45:08Z)
## Ponytail Diff
Docs-only. Rows 20-25 added; row 5 unchanged although A3 says "correct approval 5".

## Testing Ladder
unit n/a, integration n/a, component n/a, e2e n/a (documentation-only). Checked row topics against T034 items (match), row 22 against T026 (backlog, match), row 17 against T029 (done).

## Positive + Pluto Witness
Positive: rows 20-25 cover all six T034 items; rows 1-19 decisions present.
Witness 1: row 21 says "2 s at most" and "always returned within the 2 s deadline", but evidence/t040-hook-latency.md hook 2 measured 2.25 s.
Witness 2: T034 A1 cites "median about 75 ms, process start dominated"; t040 has no 75 ms figure, and the ledger row does not use it. Ticket and ledger disagree.
Witness 3: A3 "correct approval 5" not done; row 20 asserts row 5's rationale without row 5 saying it.

## Advisory Notes
- Row 21 numbers should be restated from t040 (0.23 / 2.25 / 0.37 / 0.39 s) with the 2.25 s case stated as above the 2 s deadline, or the deadline wording corrected.

## Verdict: FAIL
Fix: correct row 21 wording to match t040; either edit row 5 (or the ticket's A3 claim) so approval 5 carries the agy rationale; align the ticket's latency text with the ledger. Re-submit for QA.
