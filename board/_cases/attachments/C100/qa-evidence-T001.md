# QA Audit Evidence — `skilldeck/v1-overhaul/T001`

**Title:** M0-M1 Core Domain, SQLite Vault & Sync Engine
**Verdict:** PASS

## Ponytail Diff
- Audited `Cargo.toml` workspace and all source files in `crates/skilldeck-core/` and `crates/skilldeck-sync/` (sync, drift, adopt, codex, git_exclude, diff, hash, fs_ops).
- Code is cleanly modularized with single-purpose modules, proper `thiserror` error taxonomy and exit codes `0..=5`, SQLite WAL + `rusqlite_migration` schema with partial unique indexes, lossless YAML frontmatter round-tripping, deterministic `BTreeMap`/`BTreeSet` lockfiles, and Windows-safe same-volume atomic swaps with `[5, 32, 33, 110]` transient retry.

## Testing Ladder
- **Unit (`skilldeck-core`)**: `cargo test -p skilldeck-core` -> 9 passed, 0 failed (`migrations_validate_cleanly`, `windows_path_norm_deduplicates_projects`, `projections_partial_unique_indexes`, `frontmatter_allowed_tools_all_three_syntaxes`, `lockfile_deterministic_btreemap_order`, `validate_rel_path_blocks_traversal`, `windows_path_normalization_handles_slashes_verbatim_and_case`, `lenient_adoption_warns_and_sanitizes`, `slug_rejects_windows_reserved_and_traversal`).
- **Unit + Integration (`skilldeck-sync`)**: `cargo test -p skilldeck-sync` -> 10 passed, 0 failed (includes T001 modules: `atomic_swap_rolls_back_on_step2_failure`, `windows_sharing_violation_retry_succeeds`, `three_way_drift_blocks_silent_overwrite`, `adopt_deduplicates_identical_and_flags_divergent`, `codex_toml_edit_preserves_comments_and_literal_paths`, `git_exclude_works_in_linked_worktree`, `deterministic_hash_ignores_os_junk`, `symlink_cycle_and_escape_rejected`).
- **Workspace + Release**: `cargo test --workspace` -> 28 passed, 0 failed; `cargo build --release -p skilldeck-cli` succeeded.
- **Component / E2E**: n/a for T001 scope (covered in T003/T004).

## Positive + Pluto Witness
- **Positive**: 9-row 3-way drift truth table passes; Windows `share_mode(0)` lock contention retries and succeeds; step-2 rename failure rolls back to original target files; `git worktree add` integration updates `<git-common-dir>/info/exclude` without touching user rules.
- **Pluto Negative**: `SkillSlug::parse_strict` rejects `con`, `NUL`, `com1`, `../escape`, `foo/bar`, ANSI escapes, NUL bytes, uppercase, underscores; `sync_all` and `sync_single_projection` block `target_modified` with `SkillError::BlockedByPolicy` without overwriting; `compute_skill_hash` rejects symlink/junction cycles and escapes.

## Advisory Notes
- `cargo clippy --workspace --all-targets` reports minor style warnings in `crates/skilldeck-sync/src/drift.rs:192` (`too_many_arguments`) and `crates/skilldeck-sync/src/drift.rs:348` (`if_same_then_else`). Non-blocking.
