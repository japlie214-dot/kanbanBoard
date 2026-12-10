---
id: C104
title: "QA Audit: Read-only Plugin Discovery (skilldeck/plugin-discovery/T001)"
kind: qa
author: kb-qa
created_at: "2026-12-05T07:35:41Z"
updated_at: "2026-12-05T07:35:41Z"
tickets:
  - "skilldeck/plugin-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/plugin-discovery"
ticket_titles_json: "{\"skilldeck/plugin-discovery/T001\": \"Add read-only Plugin Discovery across runtimes\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T07:35:41Z)
## Ponytail Diff
- `crates/skilldeck-sync/src/plugins.rs`: Read-only discovery across Claude Desktop (`%APPDATA%/Claude`), Claude Code (`~/.claude/plugins`), and Antigravity (`~/.gemini/config/plugins`, `~/.gemini/antigravity/plugins`). Verified strictly read-only (`read_to_string`, `read_dir`, `symlink_metadata`, `RuleEngine::load_with_user_dir`, `scan_skill_dir`, `compute_skill_hash`, `db.list_skills()`).
- `crates/skilldeck-core/src/frontmatter.rs`: Pure in-memory fallback (`quote_unquoted_colon_scalars`) when `serde_yaml_ng::from_str` fails on unquoted top-level scalar values containing `: `, preserving original error on failure.
- `crates/skilldeck-server/src/routes.rs`, `crates/skilldeck-server/src/lib.rs`: Read-only `GET /api/v1/plugins` returning `ApiEnvelope<PluginDiscoveryResult>`.
- `crates/skilldeck-cli/src/main.rs`: Read-only `skilldeck plugins [--runtime <rt>] [--enabled-only]` with `sanitize_terminal_text` escaping on terminal output.
- `web/src/views/PluginsView.tsx`, `web/src/App.tsx`, `web/src/api/client.ts`, `web/src/api/types.ts`, `web/src/components/AppShell.tsx`: Read-only `PluginsView` with runtime/enabled/search filters and explicit `Stage copy` calling `POST /api/v1/quarantine` (`source_type: 'local'`), which copies into quarantine via `copy_skill_dir` without modifying source plugin caches.

## Testing Ladder
- **Unit**: `cargo test --workspace` -> `skilldeck_core` 9 passed, `skilldeck_lint` 5 passed, `skilldeck_sync` 12 passed.
- **Integration**: `skilldeck_server` 3 passed (including `GET /api/v1/plugins` -> `200 OK`).
- **Component / Build**: `npm --prefix web run typecheck` (0 errors), `npm --prefix web run build` (clean in 7.34s), `cargo clippy --workspace --all-targets -- -D warnings` (0 warnings).
- **E2E / Live Smoke**: `skilldeck_cli` 3 passed + live unmocked `cargo run -q -p skilldeck-cli -- --json plugins` against isolated temp `SKILLDECK_HOME` exited `0`, discovering 19 plugins / 25 enabled skills (`10666` catalog chars, `0` warnings, `0` errors) across all 3 real local runtimes.

## Positive + Pluto Witness
- **Positive**: Multi-runtime unit fixture (`discovers_plugins_across_claude_desktop_code_and_antigravity_readonly`), unquoted-colon frontmatter test, and unmocked live CLI scan all pass.
- **Pluto Witness**: `skilldeck plugins --runtime nonexistent` exited `0` with `"No plugin-bundled skills discovered."`; symlinked skill dirs under `skills/` are skipped via `symlink_metadata`; non-scalar YAML errors retain original parse error.

## Advisory Notes (P2)
- `crates/skilldeck-cli/src/main.rs:876-894`: Filtered `skills` retain unfiltered `plugin_count`/`enabled_skill_count`/`total_description_chars` in summary line.
- `crates/skilldeck-server/src/lib.rs:331-342`: `/api/v1/plugins` test asserts HTTP `200 OK` without deserializing the JSON `data` envelope.
- `crates/skilldeck-sync/src/plugins.rs:534-560`: `read_plugin_manifest` and `read_plugin_manifest_version` duplicate manifest reading logic.
- `web/src/views/PluginsView.tsx:27-42`: Navigating directly to `/plugins` triggers `api.plugins()` in both `App.tsx` and `PluginsView.tsx`.

**Verdict: PASS**
