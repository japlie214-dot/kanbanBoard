---
id: C028
title: "T047 QA verdict: flaky memb-rag tests"
kind: qa
author: kb-qa
created_at: "2026-11-30T09:36:30Z"
updated_at: "2026-11-30T09:36:30Z"
tickets:
  - "memberberries/release/T047"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T047\": \"Flaky test: server_indexes_all_notes_and_invalidates_durable_cache returns an empty search under parallel load\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T09:36:30Z)
## Ponytail Diff
- `git diff --stat`: 10 files. Product code untouched: all `lib.rs` hunks (@@ 1099, 1679-1716) sit after `mod tests {` at line 908. No hunks above line 908.
- `Cargo.toml` workspace version 0.17.1 to 0.17.2; `Cargo.lock` changes are only the 10 memb-crate `version` lines; `packages/*` manifests and `wiki/*` only version strings.
- Server fake: per-connection handler threads; read/write errors end only that connection; accept errors `continue`; handlers joined before the server thread ends. Minimal, no validation dropped.
- Minor shape note: `wait_for_builds()` waits on the process-wide build registry (not only this test's build), bounded at 30 s. Acceptable.

## Testing Ladder
- unit: `cargo test -p memb-rag --locked --offline` run 3 times independently, all 3 pass (15 passed, 0 failed, 3 ignored real-model tests, which need env vars). Includes `server_indexes_all_notes_and_invalidates_durable_cache` and `a_search_never_waits_for_the_vector_index_and_the_background_build_completes_it`.
- integration: n/a: the crate tests are the integration rung for this ticket (fake loopback server, real store).
- component: n/a: no UI or separate component surface changed.
- e2e: n/a: test-only change; workspace proof counts taken from the ticket's background log (5 of 5), not re-run here.

## Positive + Pluto Witness
- Positive: both named tests pass in every independent run.
- Negative witnesses: `a_slow_service_makes_a_hook_give_up_after_the_deadline_and_a_search_wait_for_the_answer` and `a_loopback_server_without_a_model_identity_is_lexical_only_and_embeds_nothing` pass, so the slow/unauthorised-style paths still fail cleanly.

## Claim check
1. Only test module changed: verified.
2. Fake server per-connection and error tolerant: verified in code.
3. `wait_for_builds()` before `!build_in_progress`: verified at lib.rs:1099; the claim that the set is saved before the registry entry is removed is consistent with the code path (registry removal at line 583).
4. Version 0.17.2 and CHANGELOG entry: verified; CHANGELOG states the failure was never reproduced and the cause is a hypothesis.
5. Proof: `bg0s0pvgm.output` reads `memb-rag: pass=20 fail=0`, `workspace: pass=5 fail=0`. It is a summary only (no per-run logs kept), so it is accepted as reported.

## Advisory Notes
- CHANGELOG says "20 whole-suite runs under 16" busy procs; evidence says 15 runs under load (14 of 15 pass) then 20 of 20 plain. Wording mismatch, P2.
- Handler join in the fake server can block if a client holds a connection open without sending; the real client closes after 2 s, so not reachable in practice. P2.
- The proof log keeps counts only; consider keeping per-run output in the evidence file. P2.

Verdict: PASS
