---
id: C147
title: "QA verdict T001: FAIL (2 P1)"
kind: qa
author: kb-qa
created_at: "2026-12-08T07:31:58Z"
updated_at: "2026-12-08T07:31:58Z"
tickets:
  - "skilldeck/marketplaces-all-agents/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/marketplaces-all-agents"
ticket_titles_json: "{\"skilldeck/marketplaces-all-agents/T001\": \"Marketplaces across agents: Codex scan fix, cross-agent update check, add marketplace, per-agent update on Vet\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T07:31:58Z)
## Ponytail Diff
- codex_plugins.rs reads only [marketplaces.*] and [plugins.*] via toml_edit; mcp_servers is never read. Cache layout (cache/<mp>/<plugin>/<version>, latest link, numeric version order) is correct. Clean.
- Codex plugin from another repo: latest stays None unless the plugin is the marketplace repo (same_repo). Correct.
- Antigravity: note on every catalog, no remote check. Correct.

## Testing Ladder
- unit: `cargo test --workspace` exit 0 (42+8+9+12+5 passing, 0 failed).
- component: `npm --prefix web run typecheck` exit 0; `node --test web/tests/*.test.ts` 24/24; `npm --prefix web run build` ok.
- e2e (live, read-only): GET /api/v1/marketplaces/updates returns codex openai-bundled/primary-runtime as "Ships with Codex", dna_marketplace snowball "can't tell", ponytail 5.3.3==5.3.3.
- Re-ran `--help` for claude marketplace add, codex marketplace add, codex marketplace upgrade, codex plugin add: shapes match the builders.

## Positive + Pluto Witness
- Refused up front with HTTP 400, nothing run: antigravity-cli, empty list, `-evil` source, claude-code+gemini-cli mix.

## Findings (blocking)
1. P1 surface errors. crates/skilldeck-server/src/routes.rs, post_marketplace_add loop: `results.push(execute_cli_spec(spec).await?)`. A timeout or spawn error on a later agent returns early and drops results for agents that already changed. The comment says every agent runs and gets its own result line, so the code contradicts it. The sync overview is also not refreshed. Fix: match the Result, push a failed CliExecutionResult (exit -1, stderr = error text), continue, then sync.
2. P1 unverified command shape. marketplace_updates.rs antigravity_statuses emits plugin_id `name@<catalog>`. The UI (planMarketplaceUpdate, rowUpdates) sends it as the plugin selector to build_update_commands antigravity-cli, which runs `agy plugin install name@catalog`. No agy --help check is logged for that selector. Fix: verify agy's selector against `agy plugin install --help` and pass the verified form, or send the bare name.

## Advisory Notes
- antigravity_statuses matches installed plugins by bare name across catalogs, so a same-named plugin from another source gets the built-in version. Could add a note.
- MatrixView MarketplaceGroupStatus tooltip shows only the first pending plugin, but the action runs all pending ones.
- Vet updateOne drops earlier step results if a later step throws.
- Test module in marketplace.rs has `use super::*;` after the new tests; style only.

Verdict: FAIL
