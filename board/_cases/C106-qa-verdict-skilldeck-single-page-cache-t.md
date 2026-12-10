---
id: C106
title: "QA Verdict: skilldeck/single-page-cache/T001 (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-05T09:40:10Z"
updated_at: "2026-12-05T09:40:10Z"
tickets:
  - "skilldeck/single-page-cache/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/single-page-cache"
ticket_titles_json: "{\"skilldeck/single-page-cache/T001\": \"Backend workbench snapshot cache and background refresh endpoints\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T09:40:10Z)
## Ponytail Diff
- `crates/skilldeck-core/src/db.rs`: `MIGRATION_2_SQL` (`workbench_cache` table) + `get_workbench_cache` / `set_workbench_cache` / `clear_workbench_cache` helpers.
- `crates/skilldeck-core/src/adapters.rs`, `crates/skilldeck-sync/src/adopt.rs`, `crates/skilldeck-sync/src/plugins.rs`: Antigravity CLI `~/.gemini/antigravity-cli/skills` fallback crawling + `~/.gemini/antigravity-cli/builtin` read-only bundled skill discovery.
- `crates/skilldeck-server/src/state.rs`, `lib.rs`, `routes.rs`: `WorkbenchCacheStore`, `GET /api/v1/workbench` (SWR memory/SQLite + background refresh + `cache_only`), `POST /api/v1/workbench/refresh` (single-flight), `workbench_dirty_middleware`, and shared data builders.

## Testing Ladder
- **Unit**: `skilldeck-core` (9/9, incl. `migrations_validate_cleanly`), `skilldeck-lint` (5/5), `skilldeck-sync` (12/12, incl. `discovers_plugins_across_claude_desktop_code_and_antigravity_readonly` with `antigravity_builtin_dirs` fixture & `adopt_deduplicates_identical_and_flags_divergent`).
- **Integration**: `skilldeck-server` (4/4, incl. `workbench_cache_persists_and_validates_scope` exercising live Axum router, SQLite persistence across restart, background refresh, `cache_only=1`, and `POST /api/v1/workbench/refresh`).
- **Component**: n/a (backend Rust crates; UI belongs to T002).
- **E2E**: `skilldeck-cli` `cli_e2e` (3/3).
- **`## Prove`**: `cargo clippy --workspace --all-targets -- -D warnings` (0 warnings), `cargo test --workspace` (33 passed, 0 failed).

## Positive + Pluto Witness
- Positive: `GET /api/v1/workbench?scope=global` returns `200 OK` non-blocking and completes background refresh; fresh `AppState`/`VaultDb` restart + `cache_only=1` returns `from_cache: true` with persisted `cached_at`; `POST /api/v1/workbench/refresh` returns `200 OK`; `antigravity-builtin` skills discovered read-only.
- Pluto Negative: `GET /api/v1/workbench?scope=bogus` -> `400 BAD_REQUEST`; `GET /api/v1/workbench?scope=project` (missing `project_id`) -> `400 BAD_REQUEST`.

## Advisory Notes (P2)
- `crates/skilldeck-server/src/routes.rs:1116-1123`: `workbench_dirty_middleware` only marks in-memory `cache.entries` dirty; a mutation on a cold server before the first `GET /api/v1/workbench` won't invalidate the SQLite `workbench_cache` row for a subsequent `cache_only=1` read (note `VaultDb::clear_workbench_cache` is currently unused).
- `crates/skilldeck-server/src/routes.rs:1080-1089`: `spawn_workbench_refresh` unconditionally sets `entry.db_dirty = false` on completion even if a non-`sync_lock` mutation ran mid-scan.
- Adding direct unit/integration tests for `workbench_dirty_middleware` and `adopt.rs` `fallback_global_dirs` would improve regression coverage.

## Verdict: PASS
