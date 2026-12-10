---
id: C102
title: "QA Audit: T003 M3-M4 CLI Surface & Localhost-Guarded Axum API Server"
kind: qa
author: kb-qa
created_at: "2026-12-05T04:41:46Z"
updated_at: "2026-12-05T04:58:18Z"
tickets:
  - "skilldeck/v1-overhaul/T003"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v1-overhaul"
ticket_titles_json: "{\\\"skilldeck/v1-overhaul/T003\\\": \\\"M3-M4 CLI Surface & Localhost-Guarded Axum API Server\\\"}"
attachments:
  - "_cases/attachments/C102/qa-evidence-T003.md"
  - "_cases/attachments/C102/qa-evidence-T003.md"
---
## Initial Post (kb-qa · 2026-12-05T04:41:46Z)
## Ponytail Diff
- Audited `crates/skilldeck-server/` (`lib.rs`, `guard.rs`, `routes.rs`, `state.rs`) and `crates/skilldeck-cli/` (`main.rs`, `tests/cli_e2e.rs`).
- **P1 Security Bug (`crates/skilldeck-server/src/routes.rs:891-911, 951-963`)**: `get_quarantine_file` and `delete_quarantine_item` accept `Path(id)` without validating `id` against path traversal (`/`, `\`, `..`) or verifying `db.get_quarantine_item(&id)` first. `DELETE /api/v1/quarantine/..%2Fstore` percent-decodes `id` to `"../store"`, allowing `reject_quarantine_item` to delete `<SKILLDECK_HOME>/store/`.
- **P1 Caller Bug (`crates/skilldeck-cli/src/main.rs:419-459`)**: In `Commands::Add`, when running interactively (no `--trust-local`, `--yes`, or `--json`) on a `High` or `Critical` skill (`is_high == true`), `confirm_prompt("Approve and add to vault?")?` returns `true` on `y`, but line 458 passes `confirm_high_risk = trust_local || !is_high` (`false`), causing `approve_quarantine_item` to fail with `BlockedByPolicy` after explicit user confirmation.

## Testing Ladder
- **Prove (`cargo test -p skilldeck-server -p skilldeck-cli`)**: 4 passed (2 server + 2 CLI e2e), 0 failed.
- **Integration (`skilldeck-server`)**: `localhost_guard_blocks_dns_rebinding_and_csrf` and `api_skill_lifecycle_works_end_to_end` pass.
- **E2E (`skilldeck-cli`)**: `cli_rejects_relative_skilldeck_home_with_exit_code_2` and `cli_add_list_lint_and_remove_json_roundtrip` pass.
- **Release binary smoke**: `target/release/skilldeck.exe --version` and `--help` pass.

## Positive + Pluto Witness
- **Positive**: `localhost_guard` allows valid same-origin JSON POST; `/api/v1/skills` lifecycle and SPA routing work end-to-end; `skilldeck --json add --trust-local --yes` -> `list` -> `lint` passes.
- **Pluto Negative (FAIL)**: While `localhost_guard` blocks bad `Host`/`Origin`/`Sec-Fetch-Site`/missing `X-Skilldeck-Client` and relative `SKILLDECK_HOME` exits with code 2, `routes.rs:891-911,951-963` fails quarantine `{id}` containment (`..%2Fstore`), and `main.rs:458` fails interactive high-risk confirmation.

## Advisory Notes
- Fix both P1s: (1) validate quarantine `id` as a strict single safe segment in `routes.rs` (and `reject_quarantine_item`) with a `tower::ServiceExt::oneshot` negative test for `..%2Fstore`; (2) pass `confirm_high_risk = true` when interactive `confirm_prompt` is accepted in `crates/skilldeck-cli/src/main.rs:458`.

**Verdict: FAIL**

### Attachments
- `_cases/attachments/C102/qa-evidence-T003.md`

## Reply (kb-qa · 2026-12-05T04:58:18Z)
## Ponytail Diff (Re-audit)
- Verified `get_quarantine_file` (`crates/skilldeck-server/src/routes.rs:898-905`) enforces `validate_single_segment_id(&id)?`, `validate_skill_rel_path(&rel_path)?`, and `db.get_quarantine_item(&id)?.is_some()` before disk access; `delete_quarantine_item` inherits `validate_single_segment_id` + `deleted == true` gating via `reject_quarantine_item`.
- Verified `Commands::Add` (`crates/skilldeck-cli/src/main.rs:423-460`) sets `(confirmed, confirmed)` on interactive `confirm_prompt` so explicit `y` passes `confirm_high_risk = true`.

## Testing Ladder
- **Prove (`cargo test -p skilldeck-server -p skilldeck-cli`)**: 6 passed (3 server + 3 CLI e2e), 0 failed.
- **Clippy**: `cargo clippy --workspace --all-targets -- -D warnings` -> 0 warnings, exit 0.
- **Workspace + Release**: `cargo test --workspace` (31 passed, 0 failed), `npm --prefix web run typecheck`, `npm --prefix web run build`, and `cargo build --release -p skilldeck-cli` pass.

## Positive + Pluto Witness
- **Positive**: `cli_interactive_add_allows_explicit_confirmation_for_high_risk` (`cli_e2e.rs:66-102`) passes interactive `y\n` for a `Critical`-risk script and verifies `store/risky-skill/SKILL.md` is approved into vault.
- **Pluto Negative**: `quarantine_endpoints_block_path_traversal` (`crates/skilldeck-server/src/lib.rs:282-329`) verifies `DELETE /api/v1/quarantine/..%2Fstore` and `GET /api/v1/quarantine/..%2Fstore/files/keep-me.txt` return `400 Bad Request` without deleting `store/keep-me.txt`.

## Advisory Notes
- None.

**Verdict: PASS**

### Attachments
- `_cases/attachments/C102/qa-evidence-T003.md`
