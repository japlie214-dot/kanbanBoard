# QA Audit Evidence — `skilldeck/v1-overhaul/T003`

**Title:** M3-M4 CLI Surface & Localhost-Guarded Axum API Server
**Verdict:** PASS

## Ponytail Diff
- Re-audited `crates/skilldeck-server/src/routes.rs:892-970`, `crates/skilldeck-server/src/lib.rs:282-329`, `crates/skilldeck-cli/src/main.rs:423-463`, and `crates/skilldeck-cli/tests/cli_e2e.rs:66-102`.
- Verified both P1 fixes for Case `C102`:
  1. `get_quarantine_file` validates `validate_single_segment_id(&id)?`, `validate_skill_rel_path(&rel_path)?`, and checks `db.get_quarantine_item(&id)?.is_some()` before accessing disk; `delete_quarantine_item` calls `reject_quarantine_item` which validates `id` and gates deletion on `deleted == true`.
  2. Interactive `Commands::Add` passes `confirm_high_risk = confirmed` when `confirm_prompt("Approve and add to vault?")?` returns `true`.

## Acceptance Checkpoints
- **N3 [ACCEPTANCE:MANDATORY]**: Verified `cargo test -p skilldeck-server -p skilldeck-cli` (via `cargo test --workspace`) passes all 3 `skilldeck-server` tests and all 3 `skilldeck-cli` e2e tests (6 passed, 0 failed), and `cargo clippy --workspace --all-targets -- -D warnings` passes with 0 warnings.

## Testing Ladder
- **Integration (`skilldeck-server`)**: 3 passed, 0 failed (`localhost_guard_blocks_dns_rebinding_and_csrf`, `api_skill_lifecycle_works_end_to_end`, `quarantine_endpoints_block_path_traversal`).
- **E2E (`skilldeck-cli`)**: 3 passed, 0 failed (`cli_rejects_relative_skilldeck_home_with_exit_code_2`, `cli_add_list_lint_and_remove_json_roundtrip`, `cli_interactive_add_allows_explicit_confirmation_for_high_risk`).
- **Workspace + Release + Clippy**: `cargo clippy --workspace --all-targets -- -D warnings` (exit 0); `npm --prefix web run typecheck` (0 errors); `npm --prefix web run build` (clean); `cargo test --workspace` (31 passed, 0 failed); `cargo build --release -p skilldeck-cli` succeeded.

## Positive + Pluto Witness
- **Positive**: `localhost_guard` accepts valid same-origin JSON POST; `/api/v1/skills` lifecycle and SPA routing work; `cli_interactive_add_allows_explicit_confirmation_for_high_risk` spawns `skilldeck` with a `Critical`-risk script, sends `y\n`, exits 0, and materializes `store/risky-skill/SKILL.md`.
- **Pluto Negative**: `quarantine_endpoints_block_path_traversal` verifies `DELETE /api/v1/quarantine/..%2Fstore` and `GET /api/v1/quarantine/..%2Fstore/files/keep-me.txt` return `400 Bad Request` without deleting `store/keep-me.txt`; `localhost_guard` blocks bad `Host`/`Origin`/`Sec-Fetch-Site`/missing `X-Skilldeck-Client`; relative `SKILLDECK_HOME` exits with code 2.

## Advisory Notes
- None.
