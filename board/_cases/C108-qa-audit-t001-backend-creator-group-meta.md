---
id: C108
title: "QA Audit: T001 backend creator/group metadata, persistence, and inspect API"
kind: qa
author: kb-qa
created_at: "2026-12-05T10:24:47Z"
updated_at: "2026-12-05T10:24:47Z"
tickets:
  - "skilldeck/unified-table-v04/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/unified-table-v04"
ticket_titles_json: "{\"skilldeck/unified-table-v04/T001\": \"Backend creator/group metadata, group persistence, and read-any-skill inspect API\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T10:24:47Z)
## Ponytail Diff
- `Cargo.toml`, `Cargo.lock`: workspace version `0.3.0` -> `0.4.0`.
- `crates/skilldeck-core/src/frontmatter.rs`: added `SkillFrontmatter::creator_hint()` checking `metadata` and `extra` for `author`, `creator`, `owner`, `publisher`.
- `crates/skilldeck-core/src/db.rs`, `lib.rs`: added `MIGRATION_3_SQL` (`skill_groups` table), exported `SkillGroupRecord`, and added `list_skill_groups`, `set_skill_group`, `delete_skill_group`.
- `crates/skilldeck-lint/src/rules.rs`: derived `Default` (`Clean`) on `Severity`.
- `crates/skilldeck-sync/src/adopt.rs`, `plugins.rs`: enriched `DiscoveredInstance` (`description_chars`, `creator`, `risk_grade`, `findings` via `scan_skill_dir`) and `PluginSkillEntry` (`creator` via frontmatter `creator_hint()`, manifest `author`, or `plugin_id` / `antigravity-builtin`).
- `crates/skilldeck-server/src/state.rs`, `routes.rs`, `lib.rs`: bumped `workbench_cache_key` to `workbench:v2:...`, added `groups` to `WorkbenchPayload` and `creator` to `MatrixSkillRow`, added `PUT /api/v1/groups`, `DELETE /api/v1/groups/{*item_key}`, `GET /api/v1/inspect`, `GET /api/v1/inspect/file`, and `groups_and_inspect_endpoints_enforce_policy_and_persist`.

## Testing Ladder
- **Unit**: `cargo clippy --workspace --all-targets -- -D warnings` (exit 0, 0 warnings); `skilldeck_core` 9 passed, `skilldeck_lint` 5 passed, `skilldeck_sync` 12 passed.
- **Integration**: `skilldeck_server` 5 passed (`groups_and_inspect_endpoints_enforce_policy_and_persist` against live `build_router`, `localhost_guard`, `workbench_dirty_middleware`, SQLite `VaultDb`, and filesystem `store_dir`).
- **Component**: n/a: backend-only ticket (UI covered in T002).
- **E2E**: `cli_e2e` 3 passed (34/34 workspace tests passed; `cargo build --release` skipped because `target\release\skilldeck.exe` is running on port 3847).

## Positive + Pluto Witness
- **Positive**: `PUT /api/v1/groups` -> `200 OK` and persisted in `/api/v1/workbench` `data.groups`; `DELETE /api/v1/groups/vault:demo-skill` -> `200 OK`; `GET /api/v1/inspect` on `store_dir/demo-skill` -> `200 OK` (`creator == "Tester"`); `plugins.rs` test verifies `"heydamir"` and `"Antigravity Built-in"`.
- **Negative (Pluto)**: whitespace `group_name` -> `400 BAD_REQUEST`; out-of-allowlist `inspect` path -> `409 CONFLICT` (`BlockedByPolicy`); `rel_path=../../vault.db` -> `400 BAD_REQUEST`.

## Advisory Notes
- `db.rs::delete_skill_group` does not `.trim()` `item_key` symmetrically with `set_skill_group` (P2).
- `routes.rs::inspect_skill_file` mirrors `get_skill_file` (`dir.join(&rel)` without an extra per-file `canonicalize` prefix check) (P2).
- `adopt.rs` unit tests do not yet explicitly assert the newly populated `creator`, `risk_grade`, and `findings` fields on `DiscoveredInstance` (P2).

## Verdict: PASS
