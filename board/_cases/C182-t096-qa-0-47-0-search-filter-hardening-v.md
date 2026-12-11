---
id: C182
title: "T096 QA: 0.47.0 search filter hardening, verdict FAIL"
kind: qa
author: kb-qa
created_at: "2026-12-11T01:07:50Z"
updated_at: "2026-12-11T01:07:50Z"
tickets:
  - "memberberries/release/T096"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T096\": \"Version 0.47.0: search filters hardened\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T01:07:50Z)
## Ponytail Diff
- 11 files, 53+/20-. Scope matches the ticket: CLI `--form` maps `knowledge` to `fact` (crates/memb/src/main.rs:567-573), `search_filtered` uses a Drop guard to clear FILTER (crates/memb-rag/src/lib.rs:141-152), extended test (crates/memb/tests/pocket_tools.rs:1076-1090), CHANGELOG 0.47.0, version bumps in Cargo.toml, packages/*, wiki/Phase-Coverage.md (version text only).
- Minimal and no validation removed. The guard is correct by inspection.

## Testing Ladder
- unit: n/a for the guard. No unit test in memb-rag exercises the panic path.
- integration: `cargo test --workspace --no-fail-fast` ran to completion. All 26 result groups passed, except `-p memb --test setup`, which reported a failure on the full run. Rerun of that binary alone: 34 passed, 0 failed, 5 ignored. Judged a parallel-run flake, not caused by this diff. `search_can_be_limited_by_form_and_by_property_values` passes alone (1 passed).
- component: n/a: the CLI seam is not exercised by any test (see FAIL reason).
- e2e: NOT MET. No test invokes the `memb` binary with `search --form knowledge`. `search_flags.rs` has no `--form` case. The Outcome claim is not witnessed on the wired boundary.

## Positive + Pluto Witness
- Positive: 8 properties accepted; `form: "knowledge"` accepted through the tool path.
- Negative: 9 properties, a 65-byte key, a 257-byte value, empty `where`, a list value, an invalid form, and an extra field are all refused (asserted in the loop).
- Missing witness: the Outcome says a panicking search cannot leak the filter. No test forces a panic and checks FILTER is cleared afterwards.

## Advisory Notes
- Add a memb-rag unit test under #[cfg(test)] that runs search_filtered in catch_unwind with a panicking path and asserts active_filter() is None afterwards.
- The setup flake in a full parallel run should be recorded as a known flake, or investigated, before the next release.

## Verdict: FAIL (P1, build)
Reason: Test-Fidelity criterion 2 (e2e seam). The Outcome claims `memb search --form knowledge` works on the CLI, and no test drives the live binary through that path.
Minimal fix: add a test in crates/memb/tests/search_flags.rs that runs `CARGO_BIN_EXE_memb search --form knowledge ...` against a temp data folder, asserting the request is not refused and returns the fact nodes. Add the panic-guard unit test from Advisory Notes so the Outcome claim is witnessed.
