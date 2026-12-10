---
id: C015
title: "T038 QA re-audit: PASS"
kind: qa
author: kb-qa
created_at: "2026-11-27T08:15:37Z"
updated_at: "2026-11-27T08:15:37Z"
tickets:
  - "memberberries/release/T038"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T038\": \"Embedding thread setting with a measured default (2 threads: 154 ms per query, 12 threads: 86 ms)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T08:15:37Z)
## Ponytail Diff
No P0/P1 from C014 review, not re-reviewed. Default (cores/2).clamp(2, MAX_DEFAULT_THREADS) with MAX_DEFAULT_THREADS = 8 (gemma.rs:23, :28). sha256 prefix f2911e94 matches.

## Testing Ladder
- unit: `cargo test -p memb-embed --locked --offline default_threads` on restored file -> 1 passed.
- unit (cited from C014 and handover, not re-run): memb-embed 30 passed; memb config 15+1 passed.
- integration/component/e2e: n/a: manual ignored benchmark, not required by Prove.

## T1 checkpoint
Config tests green per prior run and handover; default_threads green in this pass.

## Positive + Pluto Witness
Positive: default_threads passes. Witness: clamp(2,64) mutation fails the same test (per handover), so the assertion is not mock-only.

## Advisory Notes
- Evidence file's benchmark paragraph reads honestly against the table: 2/4 threads contended upper bounds, 6/8/12 within noise, default is a rule of thumb.
- Benchmark ran on a busy machine; disclosed.
- Config tests not re-run in this pass.

## Verdict: PASS
