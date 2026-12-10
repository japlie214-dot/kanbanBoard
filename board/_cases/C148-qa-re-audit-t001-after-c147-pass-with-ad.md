---
id: C148
title: "QA re-audit T001 after C147: PASS with advisories"
kind: qa
author: kb-qa
created_at: "2026-12-08T07:54:57Z"
updated_at: "2026-12-08T07:54:57Z"
tickets:
  - "skilldeck/marketplaces-all-agents/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/marketplaces-all-agents"
ticket_titles_json: "{\"skilldeck/marketplaces-all-agents/T001\": \"Marketplaces across agents: Codex scan fix, cross-agent update check, add marketplace, per-agent update on Vet\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T07:54:57Z)
## Ponytail Diff
- `run_cli_specs_all` (crates/skilldeck-sync/src/marketplace.rs:893) runs every spec; `execute_cli_spec` errors become a failed `CliExecutionResult` (exit -1, stderr = message) instead of aborting. Shape is minimal and the old `?` abort is gone.
- `post_marketplace_add` (crates/skilldeck-server/src/routes.rs:~2112) uses it; the sync refresh (`sync_marketplaces_from_disk`) runs after the loop regardless of per-agent failures. P1#1 resolved.
- Gemini CLI removal: no `gemini-cli` target, MCP source, or marketplace command remains in adapters/marketplace/routes. Remaining `gemini` hits are `.gemini` Antigravity paths (shared, intentional), the `gemini` LLM provider (kept by request), and format markers (see Advisory Notes).

## Testing Ladder
- unit: `cargo test --workspace` exit 0; all crates pass (5, 12, 9, 8, 43 tests; 0 failed). Includes `run_all_keeps_going_when_a_command_cannot_start` (two missing binaries give two failed lines, second agent still reported).
- integration: cli_e2e passes, asserts `gemini-cli` absent from harness list.
- component: `npm --prefix web run typecheck` clean; `node --test web/tests/*.test.ts` 24/24 pass; `npm --prefix web run build` succeeded.
- e2e: n/a for this re-audit beyond the CLI probe below (no state-changing POSTs run, no daemon restart, no release build).
- Antigravity selector probe (once, `timeout 30 agy plugin install skilldeck-probe-does-not-exist@antigravity-plugins-official </dev/null`): output `Error: plugin "skilldeck-probe-does-not-exist" not found in marketplace "antigravity-plugins-official"`. Selector parsed and resolved against the marketplace; nothing installed. Matches `agy plugin --help` documenting `plugin[@marketplace]`. P1#2 resolved.

## Positive + Pluto Witness
- Positive: add path runs all agents and refreshes sync; web tests and build green.
- Witness: missing-binary test proves a spawn failure does not drop earlier or later results; Gemini CLI negatives in tests (no gemini-cli command/compatibility/install).

## Advisory Notes (P2, not blocking)
1. crates/skilldeck-sync/src/ingest.rs:503-504, 620: `gemini-extension.json` still sets `has_gemini`, which marks a repo as a plugin package. Generic manifest classification, not a Gemini CLI target, but it is a residual Gemini-extension marker under the removal request. Consider dropping it or documenting it as a generic package format.
2. web/src/api/capabilities.ts:156 comment still names "Gemini CLI"; web/src/views/InspectorView.tsx:62 lists `gemini-extension.json` in a file-name list. Cosmetic.
3. marketplace_updates.rs / plugins.rs keep `~/.gemini/config/plugins` for Antigravity (shared Antigravity path, correct).

Verdict: PASS
