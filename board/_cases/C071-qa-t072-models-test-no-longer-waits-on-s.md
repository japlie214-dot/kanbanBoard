---
id: C071
title: "QA T072: models test no longer waits on stdin"
kind: qa
author: kb-qa
created_at: "2026-12-03T03:28:13Z"
updated_at: "2026-12-03T03:28:13Z"
tickets:
  - "memberberries/release/T072"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T072\": \"Models test stalls in full workspace runs: status_is_not_ready_when_verification_finds_a_corrupt_file... hangs with no CPU activity, passes alone in about 40 s\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T03:28:13Z)
## Process & Checkpoint Audit
Ticket in verify; start loaded spec, Prove and nonce. Execution log steps 1-5 DONE with proof. Steps 4 (console rerun, three full workspace runs) and 5 are recorded in the log, not re-run by QA (full workspace out of audit scope).

## Ponytail Diff
crates/memb/src/models.rs: `run` delegates to `run_with(root, args, &mut confirm)`; tests use a closure answering no. `status --verify` hashes once and reuses the corrupt list. Minimal, no validation removed. setup.rs interactive install unchanged by design.

## Testing Ladder
- unit: `cargo test -p memb --bin memb models:: --locked --offline` -> 9 passed, exited by itself (4.08 s).
- integration / component / e2e: n/a: <stall is a unit-test stdin seam; full workspace runs recorded in the log, not re-run>.

## Positive + Pluto Witness
- Positive: new test `the_question_goes_through_the_given_function_and_yes_skips_it` passes (asked once on remove, never with --yes, no keeps files, yes removes).
- Negative discriminator: parent commit a5a909e^ tests call `run(&root, ["remove"])` directly, which reads terminal stdin via `confirm()`. The new test does not compile there (run_with absent). Evidence records the console-stdin stall (CPU flat 9.5 s, 96 s only when killed).

## Advisory Notes
- Install tests use a local TcpListener and pinned manifest, outside this diff.

## Verdict: PASS
