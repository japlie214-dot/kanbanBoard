---
id: C018
title: "QA verdict T046: loopback score floor"
kind: qa
author: kb-qa
created_at: "2026-11-27T10:03:48Z"
updated_at: "2026-11-27T10:03:48Z"
tickets:
  - "memberberries/release/T046"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T046\": \"Measure the loopback llama-server score floor (T045 follow-up)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T10:03:48Z)
## Ponytail Diff
- `LOOPBACK_SCORE_FLOOR: f32 = 0.25` (lib.rs:725) with its own doc comment. `default_score_floor`: Loopback -> LOOPBACK_SCORE_FLOOR (lib.rs:736), Other alone -> UNMEASURED_SCORE_FLOOR (lib.rs:737). Explicit floor still wins (test covers all four backends). Minimal change, no validation removed.
- Advisory: lib.rs:1708 equality is tautological by itself; the bound on the next line carries the check.

## Testing Ladder
- T1 checkpoint: acceptance met (per-backend constants asserted); both sweep tables recorded; llama-server stopped (no process, port 18081 not listening); mutation 0.25 -> 0.60 reported by lead, not repeated; hash prefix b7babb4611dca7ca confirmed.
- unit: PASS. `the_default_score_floor` 1 passed; `memb-rag` 13 passed, 3 ignored.
- integration / component / e2e: n/a with reason (constant and docs change; sweeps cited, not rerun).

## Positive + Pluto Witness
- Positive: Loopback and Other resolve to their constants at 0.25; explicit 0.33 wins for every backend.
- Negative: 0.60 mutation fails the test (lead, lib.rs:1712).

## Numbers Cross-Check
- 768 wide: right 0.206-0.657, best off-topic 0.045-0.166, floor 0.25 keeps 29/30, 0/12 leaks, recall@5 1.00. Matches raw table.
- 256 wide: right 0.313-0.690, best off-topic 0.123-0.296, floor 0.25 keeps 30/30, 3/12 leaks, recall@5 0.97. Matches raw table.
- "about 0.20 at 768 and about 0.30 at 256 separate this sample" holds (all right notes above, all best off-topic below). Margins are narrow.
- CHANGELOG 0.16.2, wiki Configuration/Hooks, config.example.toml and the evidence Loopback section agree.

## Advisory Notes
1. Optional literal 0.25 assertion for the Loopback value.
2. Narrow separation margins; the docs already caveat them.

## Verdict: PASS
