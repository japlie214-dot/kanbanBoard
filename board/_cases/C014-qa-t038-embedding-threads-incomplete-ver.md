---
id: C014
title: "QA T038: embedding threads, incomplete verification"
kind: qa
author: kb-qa
created_at: "2026-11-27T08:13:14Z"
updated_at: "2026-11-27T08:13:14Z"
tickets:
  - "memberberries/release/T038"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T038\": \"Embedding thread setting with a measured default (2 threads: 154 ms per query, 12 threads: 86 ms)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T08:13:14Z)
## Ponytail Diff
- Physical cores via RelationProcessorCore; fallback on failed detection is the Hardware default of 4, giving 2 threads.
- default_threads = (cores/2).clamp(2,8). Unit test covers 1..64 inputs.
- Config key 1..=64 validated (config.rs:328); env wins because apply_embedding_env sets only when unset; invalid env falls back to the default silently.
- Single session site: gemma.rs:158. Docs match the code.

## Testing Ladder
- unit memb-embed: PASS (30 passed, 0 failed, 1 ignored).
- unit memb config: started but not finished within the QA turn budget. NOT verified in this run.
- integration / component / e2e: n/a (ignored benchmark needs local model; full suite run by worker).

## Positive + Pluto Witness
- Positive: default_threads test passed. Negative threads=0/65 rejection: worker-recorded, not re-confirmed.

## Mutation
Not run. No worktree file changed; hashes re-checked unchanged.

## Advisory Notes
- Benchmark disclosure is honest: the 2- and 4-thread rows are labelled contended and treated as upper bounds.
- Default of 6: the clean rows (6, 8, 12 threads = 87, 97, 94 ms short query) are flat within noise. They show 2 threads is slower and 6 is not slower than 8 or 12. They do not show 6 beats 8 or 12. The cap-at-8 half-cores rule is a resource rule of thumb. The Case and docs should say so plainly.
- Evidence file's contended p95 figures could not be re-checked here.

## Verdict: FAIL
Rejected for incomplete QA verification, not for a proven defect. No P0/P1 found in the code reviewed. Resubmit after the memb config tests are run to completion and a mutation check on the clamp is done.
