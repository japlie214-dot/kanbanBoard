---
id: C100
title: "QA Audit: T001 M0-M1 Core Domain, SQLite Vault & Sync Engine"
kind: qa
author: kb-qa
created_at: "2026-12-05T04:41:31Z"
updated_at: "2026-12-05T04:41:31Z"
tickets:
  - "skilldeck/v1-overhaul/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v1-overhaul"
ticket_titles_json: "{\"skilldeck/v1-overhaul/T001\": \"M0-M1 Core Domain, SQLite Vault & Sync Engine\"}"
attachments:
  - "_cases/attachments/C100/qa-evidence-T001.md"
---
## Initial Post (kb-qa · 2026-12-05T04:41:31Z)
## Ponytail Diff
- Audited `Cargo.toml`, `crates/skilldeck-core/`, and `crates/skilldeck-sync/` (sync, drift, adopt, codex, git_exclude, diff, hash, fs_ops).
- Clean modular domain, SQLite WAL + `rusqlite_migration`, strict/lenient `SkillSlug`, Windows path normalization + extended-length helpers, deterministic `BTreeMap`/`BTreeSet` lockfiles, same-volume atomic copy swap with rollback + Win32 `[5, 32, 33, 110]` retries, 9-row 3-way drift state machine, `adopt` dedupe/conflict scanner, `toml_edit` Codex toggle, and worktree-safe `<git-common-dir>/info/exclude`.

## Testing Ladder
- **Unit (`skilldeck-core`)**: `cargo test -p skilldeck-core` -> 9 passed, 0 failed.
- **Unit + Integration (`skilldeck-sync`)**: `cargo test -p skilldeck-sync` -> 10 passed, 0 failed (covers all T001 sync/drift/adopt/codex/git_exclude/hash/fs_ops tests).
- **Workspace**: `cargo test --workspace` -> 28 passed, 0 failed.
- **Component / E2E**: n/a for T001 scope (covered in T003/T004).

## Positive + Pluto Witness
- **Positive**: 9-row drift truth table passes; step-2 rename failure rolls back; Windows `share_mode(0)` lock retry succeeds; real `git worktree add` integration updates `<git-common-dir>/info/exclude`.
- **Pluto Negative**: `SkillSlug::parse_strict` rejects `con`, `NUL`, `com1`, `../escape`, `foo/bar`, ANSI escapes, NUL bytes, uppercase, underscores; `sync_all` & `sync_single_projection` block `target_modified` with `BlockedByPolicy`; `compute_skill_hash` rejects symlink/junction cycles and escapes.

## Advisory Notes
- `cargo clippy --workspace --all-targets` reports non-blocking style warnings in `crates/skilldeck-sync/src/drift.rs:192` (`too_many_arguments`) and `crates/skilldeck-sync/src/drift.rs:348` (`if_same_then_else`).

**Verdict: PASS**

### Attachments
- `_cases/attachments/C100/qa-evidence-T001.md`
