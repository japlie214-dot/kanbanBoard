---
id: C110
title: "QA Audit: T001 unified SQLite group color sync and trimmed delete"
kind: qa
author: kb-qa
created_at: "2026-12-05T10:48:00Z"
updated_at: "2026-12-05T10:48:00Z"
tickets:
  - "skilldeck/color-groups-v05/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/color-groups-v05"
ticket_titles_json: "{\"skilldeck/color-groups-v05/T001\": \"Unify custom group color updates across members in SQLite\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T10:48:00Z)
## Ponytail Diff
- `crates/skilldeck-core/src/db.rs`:
  - `VaultDb::set_skill_group` (`L1029-L1035`): validates trimmed `clean_color.len() <= 32`, returning `SkillError::InvalidArgs("color_key must be at most 32 characters")` when exceeded.
  - `VaultDb::set_skill_group` (`L1046-L1051`): after upserting the target `item_key`, propagates explicit `Some(color)` across all rows sharing `group_name` via `UPDATE skill_groups SET color_key = ?1, updated_at = ?2 WHERE group_name = ?3` without overwriting existing group colors when `color_key` is `None`/whitespace.
  - `VaultDb::delete_skill_group` (`L1060-L1066`): trims `item_key` (`item_key.trim()`) symmetrically with `set_skill_group`.
  - `db::tests::skill_groups_sync_hex_colors_across_members` (`L1249-L1261`): verifies hex `color_key` sync (`#8b5cf6` -> `#10b981`) across `"Design"` members and trimmed deletion (`" local:unslop "`).

## Testing Ladder
- **Unit**: `cargo clippy --workspace --all-targets -- -D warnings` (exit 0, 0 warnings); `cargo test --workspace` -> `skilldeck_core` 10 passed, `skilldeck_lint` 5 passed, `skilldeck_sync` 12 passed.
- **Integration**: `skilldeck_server` 5 passed (`groups_and_inspect_endpoints_enforce_policy_and_persist` exercises live Axum `PUT /api/v1/groups`, `GET /api/v1/workbench`, `DELETE /api/v1/groups/{*item_key}` backed by real SQLite `VaultDb`).
- **Component**: n/a: SQLite persistence ticket (`crates/skilldeck-core/src/db.rs` only; UI changes live in T002).
- **E2E**: `cli_e2e` 3 passed (35/35 workspace tests passed, 0 failed, 0 ignored; `cargo build --release` not run because `skilldeck.exe` v0.5.0 is running on port 3847).

## Positive + Pluto Witness
- **Positive**: `skill_groups_sync_hex_colors_across_members` passes on real in-memory SQLite with migrations; live server test verifies `PUT /api/v1/groups` -> `200 OK` -> `/api/v1/workbench` persistence -> `DELETE` -> `200 OK`.
- **Negative (Pluto)**: Live server test verifies whitespace `group_name` -> `400 BAD_REQUEST`. Code/caller audit confirms `color_key.len() > 32` returns `SkillError::InvalidArgs` (`state.rs:69` -> `400 BAD_REQUEST`), whitespace `color_key` filters to `None` cleanly, and absent/blank `delete_skill_group` returns `Ok(false)`.

## Advisory Notes
- `db::tests` does not yet include an explicit unit test asserting `color_key.len() > 32` rejection or `color_key = None` preservation of existing member colors (P2).
- `set_skill_group` executes `INSERT ... ON CONFLICT` + `UPDATE` sequentially without an explicit SQLite transaction (safe under `Mutex<VaultDb>`, P2).

## Verdict: PASS
