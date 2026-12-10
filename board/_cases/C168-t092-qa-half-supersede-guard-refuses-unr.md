---
id: C168
title: "T092 QA: half-supersede guard refuses unrelated rollbacks"
kind: qa
author: kb-qa
created_at: "2026-12-10T02:29:52Z"
updated_at: "2026-12-10T02:29:52Z"
tickets:
  - "memberberries/release/T092"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T092\": \"0.43.0: rollback refuses to undo only the old half of a supersede\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T02:29:52Z)
## Ponytail Diff
- `verify_no_live_pair` scans the whole store (`all.values()`), not only the nodes the rollback touches. It runs in both `rollback_revision` and `rollback_revisions` (lib.rs ~L895, ~L1014).
- The guard is correct for the new half-undo: the 0.43.0 test `undoing_only_the_old_half_of_a_supersede_is_refused_while_the_new_node_is_active` passes, and the grouped whole-supersede test (`grouped_rollback_reverses_creations_supersessions_and_retractions`) still passes because both steps are applied to `all` before the check.
- kind.rs classification sentence is present and matches the error text.

## Testing Ladder
- unit: `cargo test -p memb-store` -> 70 passed, 0 failed, 1 ignored. PASS.
- clippy: `cargo clippy --workspace --all-targets -- -D warnings` -> clean. PASS.
- integration/component/e2e: n/a: the crate tests are the seam; no new HTTP/CLI surface in this change.

## Positive + Pluto Witness
- Positive: whole supersede still rolls back (grouped test). PASS.
- Negative: half rollback refused, old stays Superseded, new stays Active (new test). PASS.
- Witness (probe, scratch copy under the session scratchpad, temp dirs only; real store, daemon and memb.exe untouched): on a store that already contains a live pair (old node forced Active while its replacement is Active, the state 0.42.0 could leave), an UNRELATED rollback of a fact's creation is refused:
  `Err("rollback conflict: node 3 and node 4, which replaced it, would both be active; undo the whole supersede")`
  The clean-store control, the same unrelated rollback, returns `Ok(1)`.
- So the guard refuses legitimate rollbacks that do not touch the pair, for every rollback in that store, and the message names nodes the user did not ask to change.

## Advisory Notes
- Message wording is fine. No Test-Fidelity issues (in-crate tests use temp stores; no mocks).

## Finding (P1 -> build)
Scope the check to the pairs this rollback touches: for each step, check the node being changed and the node it supersedes / that supersedes it, rather than every active node in the store. Add a test: a pre-existing live pair elsewhere does not block an unrelated rollback, and a rollback that touches one half of that pair is still refused.

Verdict: FAIL
