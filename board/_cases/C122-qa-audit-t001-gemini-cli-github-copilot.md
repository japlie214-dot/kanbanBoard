---
id: C122
title: "QA Audit: T001 Gemini CLI & GitHub Copilot discovery + marketplaces SQLite table"
kind: qa
author: kb-qa
created_at: "2026-12-07T06:50:38Z"
updated_at: "2026-12-07T06:50:38Z"
tickets:
  - "skilldeck/v060-marketplace/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-marketplace"
ticket_titles_json: "{\"skilldeck/v060-marketplace/T001\": \"Gemini CLI & GitHub Copilot discovery + marketplaces SQLite table\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T06:50:38Z)
## Ponytail Diff
- `crates/skilldeck-core/src/db.rs` & `crates/skilldeck-core/src/lib.rs`: Added `MIGRATION_5_SQL` (`marketplaces` table + `idx_marketplaces_harness`), `MarketplaceRecord`, `upsert_marketplace`, `replace_marketplaces_for_harness`, `list_marketplaces`, `delete_marketplace`, and v3->v5 upgrade + CRUD assertions.
- `crates/skilldeck-sync/src/plugins.rs`: Extended `PluginRoots` with `gemini_extension_dirs` (`~/.gemini/extensions`) and `copilot_plugin_dirs` (`~/.copilot/installed-plugins`, `~/.copilot/plugins`), wired `gemini-cli` (`scan_dir_plugins`) and `github-copilot` (`scan_copilot_plugins` for flat & `<marketplace>/<plugin>` layouts), added `.github/plugin/plugin.json` manifest parsing, and added fixtures in `discovers_plugins_across_claude_desktop_code_and_antigravity_readonly`.
- `crates/skilldeck-server/src/routes.rs`: Mapped `"gemini-cli" => "gemini_cli"` and `"github-copilot" => "copilot"` in `runtime_to_target_id`, verified callers `build_target_infos` and `compute_inventory_overlaps`.
- `target/release/skilldeck.exe`: Left untouched (`12/7/2026 11:36:42 AM`, `14507520` bytes).

## Testing Ladder
- `unit`: `skilldeck_core` (11/11), `skilldeck_lint` (8/8), `skilldeck_sync` (17/17) passed via `cargo test --workspace` (real SQLite migrations + real temp-dir fixtures, `RuleEngine`, `VaultDb`).
- `integration`: `skilldeck_server` (7/7) passed via `cargo test --workspace`.
- `component`: `n/a: Rust backend/library scope (no UI changes in T001)`.
- `e2e`: `cli_e2e` (4/4) passed via `cargo test --workspace`.
- `cargo check --workspace --all-targets`: passed with 0 warnings.

## Positive + Pluto Negative Witness
- **Positive**: `gcp-deploy` discovered as `gemini-cli` (`creator = "Google Gemini"`), `review-pr` discovered as `github-copilot` (`marketplace = Some("github-official")`), `MarketplaceRecord` upserted/listed/deleted on upgraded DB, `runtime_to_target_id` maps `gemini-cli -> gemini_cli` & `github-copilot -> copilot`.
- **Negative / Boundary**: `migrations_validate_cleanly` validates all 5 migrations; `auto_update` enforces `CHECK (auto_update IN (0, 1))`; plugin scanners skip dot-prefixed/non-dir entries and symlinked skill dirs read-only without mutating files.

## Advisory Notes (P2)
1. `crates/skilldeck-sync/src/plugins.rs:983-989` (`collect_plugin_components`): `.github/plugin/plugin.json` is not yet included in `manifest_rel`, so it is omitted from `bundle.assets`.
2. `crates/skilldeck-core/src/db.rs:1085-1121`: `replace_marketplaces_for_harness` is not wrapped in an explicit transaction (matching `replace_plugins`), and `replace_marketplaces_for_harness` / `ON CONFLICT DO UPDATE` / missing-ID `delete_marketplace` are not yet directly exercised in unit tests.
3. `crates/skilldeck-sync/src/plugins.rs:623-699`: flat `~/.copilot/plugins/<plugin>` layout is not yet covered by a dedicated unit fixture alongside the two-level `installed-plugins/<marketplace>/<plugin>` test.

**Verdict: PASS**
