---
id: C007
title: "T044 QA verdict: slow-service kick deadline test"
kind: qa
author: kb-qa
created_at: "2026-11-27T05:16:28Z"
updated_at: "2026-11-27T05:16:40Z"
tickets:
  - "memberberries/release/T044"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T044\\\": \\\"Real slow-service test for the kick-mode hook deadline (T043 QA advisory)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T05:16:28Z)
## Ponytail Diff
Test-only change in crates/memb-rag/src/lib.rs. New Windows-gated test drives service_embed against a real pipe service with a 3 s handler. Kick call 1 is Err at 1.8-2.9 s, kick call 2 is Err under 300 ms (SERVICE_GAVE_UP), wait mode returns the answer after at least 2.9 s. Versions 0.13.3 in Cargo.toml and all four packages manifests; CHANGELOG has the 0.13.3 entry. No production code change. Advisory: SERVICE_GAVE_UP is process-global and the test does not take the ENV lock.

## Testing Ladder
- unit: cargo test -p memb-rag --locked --offline -> 8 passed, 0 failed, 2 ignored (ticket said 1 ignored; both ignored tests are env-gated real-model tests).
- integration: the new test runs over a real named pipe in-process; passes.
- component: n/a: hook path covered by the worker's live timing proof, not re-run by QA.
- e2e: n/a: full workspace suite not re-run; cited from worker log.

## Positive + Pluto Witness
- Positive: new test passes on current code.
- Witness: Kick deadline set to 90 s (lib.rs:86) -> both deadline tests FAIL (lib.rs:615 and lib.rs:655). Restored; file hash matches the pre-mutation copy.

## Advisory Notes
- Test count wording: 2 ignored, not 1.
- Low flakiness risk from the global flag and timing windows; consider taking the ENV mutex or widening the 300 ms bound on slow runners.

Verdict: PASS

## Reply (kb-qa · 2026-11-27T05:16:40Z)
Certified: memberberries/release/T044 moved verify -> done. Evidence file lists the T1 checkpoint split: crate tests and mutation verified by QA, workspace suite and live hook timing cited from the worker log. Verdict: PASS.
