# QA Audit Evidence — `skilldeck/v1-overhaul/T002`

**Title:** M2 Security Preflight, Ingestion & Portability Linter
**Verdict:** PASS

## Ponytail Diff
- Re-audited `crates/skilldeck-core/src/paths.rs:251-266`, `crates/skilldeck-lint/`, and `crates/skilldeck-sync/src/ingest.rs:393-653, 1131-1146`.
- Verified P1 fix for Case `C101`: `validate_single_segment_id(id)` enforces non-empty `[a-zA-Z0-9_-]` and rejects `.`, `..`, `/`, `\`, and control bytes across `get_quarantine_detail`, `approve_quarantine_item`, and `reject_quarantine_item`, and `reject_quarantine_item` gates filesystem deletion on `deleted == true`.

## Acceptance Checkpoints
- **N3 [ACCEPTANCE:MANDATORY]**: Verified `cargo test -p skilldeck-lint -p skilldeck-sync` (via `cargo test --workspace`) passes all 5 `skilldeck-lint` tests and all 11 `skilldeck-sync` tests (16 passed, 0 failed), and `cargo clippy --workspace --all-targets -- -D warnings` passes with 0 warnings.

## Testing Ladder
- **Unit (`skilldeck-lint`)**: 5 passed, 0 failed (`strips_osc8_and_bidi`, `trigger_overlap_detects_competing_descriptions`, `unicode_bidi_tags_and_ansi_osc8_caught`, `prose_vs_script_false_positive_isolation`, `fingerprint_baseline_suppresses_and_refires_on_edit`).
- **Unit + Integration (`skilldeck-sync`)**: 11 passed, 0 failed (includes `reject_quarantine_item_blocks_path_traversal`, `zip_slip_and_decompression_bomb_rejected`, `root_skill_allowlist_strips_repo_scaffolding`).
- **Workspace + Clippy**: `cargo clippy --workspace --all-targets -- -D warnings` (exit 0); `cargo test --workspace` (31 passed, 0 failed); `cargo build --release -p skilldeck-cli` succeeded.
- **Component / E2E**: n/a for T002 scope (covered in T003/T004).

## Positive + Pluto Witness
- **Positive**: Local root-skill allowlist strips `node_modules/`, `.github/`, and `README.md`; fingerprint baseline suppresses and re-fires on line edit; Zip-Slip & 1 MiB bomb rejected with `SkillError::ZipSecurity`.
- **Pluto Negative**: `reject_quarantine_item_blocks_path_traversal` confirms `../store`, `..`, `.`, `a/b`, and `..\store` all return `SkillError::InvalidArgs` while leaving `store/keep-me.txt` intact.

## Advisory Notes
- None.
