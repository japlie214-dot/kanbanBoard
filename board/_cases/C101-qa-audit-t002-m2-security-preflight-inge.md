---
id: C101
title: "QA Audit: T002 M2 Security Preflight, Ingestion & Portability Linter"
kind: qa
author: kb-qa
created_at: "2026-12-05T04:41:46Z"
updated_at: "2026-12-05T04:58:18Z"
tickets:
  - "skilldeck/v1-overhaul/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v1-overhaul"
ticket_titles_json: "{\\\"skilldeck/v1-overhaul/T002\\\": \\\"M2 Security Preflight, Ingestion & Portability Linter\\\"}"
attachments:
  - "_cases/attachments/C101/qa-evidence-T002.md"
  - "_cases/attachments/C101/qa-evidence-T002.md"
---
## Initial Post (kb-qa · 2026-12-05T04:41:46Z)
## Ponytail Diff
- Audited `crates/skilldeck-lint/` and `crates/skilldeck-sync/src/ingest.rs`.
- `skilldeck-lint` RegexSet, Unicode/ANSI scanner, blast-radius classifier, fingerprint baselines, budgets, TF-IDF trigger overlap, and Zip-Slip/bomb archive guards are solid.
- **P1 Security Bug (`crates/skilldeck-sync/src/ingest.rs:640-647`)**: `reject_quarantine_item(db, layout, id)` invokes `let item_dir = layout.quarantine_item_dir(id); if item_dir.exists() { remove_materialized_path(&item_dir)?; }` without validating `id` as a single safe path segment or requiring `deleted == true` from `db.delete_quarantine_item(id)?`. Passing `id = "../store"` or `".."` traverses out of `quarantine/` and deletes `vault/store/` (or `SKILLDECK_HOME`).

## Testing Ladder
- **Prove (`cargo test -p skilldeck-lint -p skilldeck-sync`)**: 15 passed (5 lint + 10 sync), 0 failed.
- **Unit (`skilldeck-lint`)**: 5 passed.
- **Integration (`skilldeck-sync::ingest`)**: 2 passed (Zip-Slip/bomb rejection, root-skill allowlist).
- **Component / E2E**: n/a for T002 scope.

## Positive + Pluto Witness
- **Positive**: Local root-skill allowlist strips `node_modules/`, `.github/`, and `README.md`; fingerprint baseline suppresses and re-fires on line edit; Zip-Slip & 1 MiB bomb rejected with `SkillError::ZipSecurity`.
- **Pluto Negative (FAIL)**: `reject_quarantine_item(&db, &layout, "../store")` at `crates/skilldeck-sync/src/ingest.rs:640-647` deletes `layout.store_dir()` even though `db.delete_quarantine_item("../store")` returned `Ok(false)`.

## Advisory Notes
- Fix: validate `id` as a single safe non-traversal segment before resolving `quarantine_item_dir(id)` and add a negative unit test verifying `../store` returns `InvalidArgs` without deleting `store/`.

**Verdict: FAIL**

### Attachments
- `_cases/attachments/C101/qa-evidence-T002.md`

## Reply (kb-qa · 2026-12-05T04:58:18Z)
## Ponytail Diff (Re-audit)
- Verified `validate_single_segment_id(id)` in `crates/skilldeck-core/src/paths.rs:251-266` and its enforcement across `get_quarantine_detail`, `approve_quarantine_item`, and `reject_quarantine_item` (`crates/skilldeck-sync/src/ingest.rs:400, 506, 644`), plus gating deletion on `if deleted` (`ingest.rs:646`).

## Testing Ladder
- **Prove (`cargo test -p skilldeck-lint -p skilldeck-sync`)**: 16 passed (5 lint + 11 sync), 0 failed.
- **Clippy**: `cargo clippy --workspace --all-targets -- -D warnings` -> 0 warnings, exit 0.
- **Workspace + Release**: `cargo test --workspace` (31 passed, 0 failed) and `cargo build --release -p skilldeck-cli` pass.

## Positive + Pluto Witness
- **Pluto Negative (PASS)**: `reject_quarantine_item_blocks_path_traversal` (`ingest.rs:1131-1146`) verifies `../store`, `..`, `.`, `a/b`, and `..\store` return `SkillError::InvalidArgs` and preserve `store/keep-me.txt`.

## Advisory Notes
- None.

**Verdict: PASS**

### Attachments
- `_cases/attachments/C101/qa-evidence-T002.md`
