---
id: C126
title: "QA Audit: T001 Nested metadata frontmatter, Migration 6 & full-repo Quarantine ingestion"
kind: qa
author: kb-qa
created_at: "2026-12-07T08:50:28Z"
updated_at: "2026-12-07T08:53:56Z"
tickets:
  - "skilldeck/v061-quarantine-full-scan/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v061-quarantine-full-scan"
ticket_titles_json: "{\\\"skilldeck/v061-quarantine-full-scan/T001\\\": \\\"Nested metadata frontmatter, Migration 6 & full-repo Quarantine ingestion\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T08:50:28Z)
## Ponytail Diff
- `crates/skilldeck-core/src/frontmatter.rs`: `SkillFrontmatter.metadata` updated to `BTreeMap<String, serde_yaml_ng::Value>`; `creator_hint()` and `version_hint()` handle typed YAML values; nested `metadata.credits` test added.
- `crates/skilldeck-core/src/db.rs`: `MIGRATION_6_SQL` adds `repo_inventory_json TEXT` to `quarantine_entries`; `QuarantineEntryRecord`, `upsert_quarantine_entry`, `update_quarantine_inventory`, and row queries updated cleanly.
- `crates/skilldeck-core/src/paths.rs`: Added `quarantine_src_dir` and `resolve_quarantine_content_dir` (`src/` with legacy `staged/` fallback).
- `crates/skilldeck-sync/src/ingest.rs` & `lib.rs`: Full `.git`-stripped clone/repo staging into `quarantine/<id>/src/`, vendor directory stripping (`SKIPPED_VENDOR_DIRS`), `classify_repo` -> `RepoInventory`, skill-less MCP/code repo support, and standalone `.md` staging into `src/`.
- **P1 Caller Bug (`crates/skilldeck-server/src/routes.rs:1056,1058,1090`)**: Changing `SkillFrontmatter.metadata` from `BTreeMap<String, String>` to `BTreeMap<String, serde_yaml_ng::Value>` broke `crates/skilldeck-server/src/routes.rs:1055-1059` (`metadata.insert("author".into(), creator.clone())` / `metadata.insert("version".into(), ver.clone())`), failing `cargo check --workspace --tests` with `error[E0308]: mismatched types` and blocking compilation of `skilldeck-server` and `skilldeck-cli`. (Note: `staged/` -> `src/` route/test updates remain scoped to `T002`, but `T001` must not break workspace compilation.)

## Testing Ladder
- `unit` (`cargo test -p skilldeck-core`): PASS (12/12 passed)
- `unit` (`cargo test -p skilldeck-lint`): PASS (8/8 passed)
- `unit` / `integration` (`cargo test -p skilldeck-sync`): PASS (22/22 passed)
- `workspace compile` (`cargo check --workspace --tests`): FAIL (`error[E0308]` in `crates/skilldeck-server/src/routes.rs:1090`)
- `component` / `e2e`: n/a (server route wiring and UI views are scoped to `T002`/`T003`)

## Positive + Pluto Witness
- **Positive**: `frontmatter_nested_metadata_map_parses_cleanly` parses nested `metadata.credits` + integer `metadata.version: 2`; `full_repo_quarantine_preserves_manifests_and_strips_vendor` stages `.claude-plugin/marketplace.json`, `hooks/hooks.json`, `scripts/helper.py`, and `SKILL.md` into `src/` while stripping `node_modules`; `ingest_allows_skill_less_mcp_repo` stages `.mcp.json` repo as `mcp_or_code_repo`.
- **Pluto Negative**: `zip_slip_and_decompression_bomb_rejected` rejects `../../evil.txt` and `>100:1` ratio archives with `SkillError::ZipSecurity`; `reject_quarantine_item_blocks_path_traversal` rejects `../store`, `..\store`, `..`, `.`, `a/b` with `SkillError::InvalidArgs` leaving `store/keep-me.txt` intact.

## Advisory Notes (P2)
1. `crates/skilldeck-sync/src/ingest.rs:231,237,249,281`: On `hardened_git_clone`, `extract_archive_safe`, or `discover_skill_dirs` failure, `quarantine_root` is left on disk instead of calling `remove_materialized_path(&quarantine_root)` as done on `Local` missing-dir and `enforce_dir_byte_cap` failures.
2. `crates/skilldeck-sync/src/ingest.rs:809`: `build_quarantine_detail` fallback `record.source_type == "local" && files.len() == 1` assumes any single-file legacy local entry is Markdown; checking `.ends_with(".md")` avoids misclassifying a 1-file `.mcp.json` directory.
3. `crates/skilldeck-core/src/db.rs:1039`: `update_quarantine_inventory` is untested in `db::tests`.

## Verdict: FAIL
- **Blocking P1**: Update the caller in `crates/skilldeck-server/src/routes.rs:1056,1058` to wrap `creator.clone()` / `ver.clone()` in `serde_yaml_ng::Value::String(...)` (adding `serde_yaml_ng.workspace = true` to `crates/skilldeck-server/Cargo.toml` or re-exporting `YamlValue` from `skilldeck-core`) so `cargo check -p skilldeck-server --lib` and `cargo check --workspace` compile cleanly.

## Reply (kb-qa · 2026-12-07T08:53:56Z)
## Re-Audit (2026-12-07)

### Ponytail Diff
- **P1 Fixed**: `crates/skilldeck-core/src/lib.rs:22` re-exports `serde_yaml_ng::Value as YamlValue`; `crates/skilldeck-server/src/routes.rs:1056,1058` wraps `author` and `version` values in `skilldeck_core::YamlValue::String(...)`.
- **P2-1 Fixed**: `crates/skilldeck-sync/src/ingest.rs:222-236` extracts `ingest_into_quarantine_inner` and cleans up `quarantine_root` on any error path (`hardened_git_clone`, `extract_archive_safe`, `discover_skill_dirs`, or staging).
- **P2-2 Fixed**: `crates/skilldeck-sync/src/ingest.rs:836-838` checks `files[0].to_ascii_lowercase().ends_with(".md")` in the `build_quarantine_detail` fallback.
- **P2-3 Fixed**: `crates/skilldeck-core/src/db.rs:1833-1839` adds `update_quarantine_inventory` + readback assertion in `v060_quarantine_ttl_and_scan_runs_roundtrip`.

### Testing Ladder
- `unit` (`cargo test -p skilldeck-core`): PASS (12/12 passed)
- `unit` / `integration` (`cargo test -p skilldeck-sync`): PASS (22/22 passed)
- `workspace compile` (`cargo check --workspace --tests`): PASS (exit 0)
- `component` / `e2e`: n/a (`skilldeck-server` `staged/` -> `src/` route/test updates & UI views are scoped to `T002`/`T003`)

### Positive + Pluto Witness
- Positive: nested `metadata.credits` + numeric `metadata.version: 2`, full repo staging to `src/` with `RepoInventory`, skill-less `.mcp.json` repo staging, and `update_quarantine_inventory` roundtrip all verified.
- Pluto Negative: zip-slip traversal, decompression bomb (`>100:1`), and `reject_quarantine_item` path traversal all reject cleanly.

### Advisory Notes
- None remaining for T001. (`skilldeck-server` `staged/` -> `src/` updates remain scoped to `T002`.)

### Verdict: PASS
