---
id: C174
title: "T092 re-audit: touched-only pair check (C168 rework)"
kind: qa
author: kb-qa
created_at: "2026-12-10T03:13:38Z"
updated_at: "2026-12-10T03:13:38Z"
tickets:
  - "memberberries/release/T092"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T092\": \"0.43.0: rollback refuses to undo only the old half of a supersede\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T03:13:38Z)
## Ponytail Diff
- `verify_no_live_pair(all, touched)` in `crates/memb-store/src/lib.rs` (~L586): scans active nodes whose `supersedes` points at an active old node, and refuses only when `touched` contains either half. Minimal; no validation removed.
- `rollback_revision` (single update path) passes `[restored.id]`. `rollback_revisions` passes the `to.id` of every step, i.e. the nodes the rollback writes. Both call sites sit before the write transaction. Correct.
- Scope: only lib.rs tests plus version/CHANGELOG as expected. No format/tool change.

## Testing Ladder
- unit: `cargo test -p memb-store` -> 71 passed, 0 failed, 1 ignored (pre-existing ignore `version_check_cost`).
- integration: `cargo clippy --workspace --all-targets -- -D warnings` -> clean. Workspace test figures are the author's log (537 passed); not re-run here.
- component: n/a: store-only change, no UI/tool surface.
- e2e: n/a: no CLI/daemon path exercised; real store and daemon were not touched.

## Positive + Pluto Witness
Probes ran in a scratch copy of the repo, temp stores only (`std::env::temp_dir`), log at scratchpad probe-run2.log:
- A (forced live pair 3/4, unrelated fact creation rollback): Ok(1). Fact retracted; nodes 3 and 4 stay Active. PASS.
- B1 (unforced pair, grouped rollback of `supersede_old` plus an unrelated `remember`): Err "node 3 and node 4, which replaced it, would both be active". Nothing changed; unrelated fact still Active; its single rollback then Ok. PASS.
- B2 (forced pair, grouped rollback of `update` on new node 4 plus unrelated `remember`): Err "both be active"; desc unchanged; fact still Active. PASS.
- C (whole supersede group `supersede_old`+`supersede_new`): Ok(2). Node 3 Active, node 4 Retracted. PASS.
- Note: a forced-pair group touching the old node directly is caught earlier by the after-image conflict check ("node 3 differs from revision 4 after-image"), so the pair check is not reached on that path. Refusal is still correct; only the message differs.

## Advisory Notes
- Probe B first attempt was my own setup error (forcing node 3 changed its after-image); fixed and rerun, not a product issue.
- The forced-pair old-node case gives the after-image conflict message rather than the supersede message. Acceptable.
- Temp probe dirs removed on success paths only.

Verdict: PASS
