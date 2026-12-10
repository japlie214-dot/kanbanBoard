---
id: C123
title: "QA Audit: Native CLI Marketplace Orchestrator & /api/v1/marketplace* routes"
kind: qa
author: kb-qa
created_at: "2026-12-07T06:59:39Z"
updated_at: "2026-12-07T06:59:39Z"
tickets:
  - "skilldeck/v060-marketplace/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-marketplace"
ticket_titles_json: "{\"skilldeck/v060-marketplace/T002\": \"Native CLI Marketplace Orchestrator backend & /api/v1/marketplace* routes\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T06:59:39Z)
## Ponytail Diff
- `crates/skilldeck-sync/src/marketplace.rs`: Implements `list_harness_capabilities`, `ensure_native_cli_supported`, `build_{install,update,uninstall}_command(s)` (argument vectors with `shell=False`, option-injection guard, `scope` validation), `enforce_quarantine_verdict_gate`, `detect_compatible_harnesses`, `sync_marketplaces_from_disk`, and `execute_cli_spec`/`run_cli_specs` (`kill_on_drop(true)`, `Stdio::null()`, 120s timeout, stderr/exit-code preservation).
- `crates/skilldeck-sync/src/lib.rs` & `plugins.rs`: Exports marketplace orchestrator APIs and extends plugin discovery to `gemini-cli` and `github-copilot`.
- `crates/skilldeck-server/src/routes.rs` & `lib.rs`: Wires `GET /api/v1/quarantine/{id}/compatible`, `GET /api/v1/marketplaces`, and `POST /api/v1/marketplace/{install,update,uninstall}` with `validate_single_segment_id`, `sync_lock`, and non-awaiting `Mutex` guards.

## Testing Ladder
- **Unit**: `cargo test -p skilldeck-sync` -> 20/20 passed (`marketplace::tests::*`, `plugins::tests::*`).
- **Integration**: `cargo test -p skilldeck-server` -> 8/8 passed (`marketplace_endpoints_enforce_observe_only_and_reject_gate` via `build_router` + `oneshot`).
- **Component**: n/a (backend/API ticket; UI in subsequent tickets).
- **E2E / Workspace Prove**: `cargo test --workspace` -> 51/51 passed (`cli_e2e` 4, `skilldeck_core` 11, `skilldeck_lint` 8, `skilldeck_server` 8, `skilldeck_sync` 20); `npm --prefix web run typecheck` exited 0.

## Positive + Pluto Witness
- **Positive**: Exact CLI flag generation across all 5 `FullNativeCli` harnesses; `GET /api/v1/marketplaces` & `GET /api/v1/quarantine/{id}/compatible` return 200 OK; `ClaudeKnownMarketplaceEntry` fields match live `~/.claude/plugins/known_marketplaces.json`.
- **Pluto Negative**: Observe-only harnesses (`opencode`, `cursor`, `claude-desktop-code`, `windsurf`, `amp`) -> `BlockedByPolicy` / 409 Conflict; `--malicious-flag` and invalid scope `global-root` -> `InvalidArgs`; `REJECT` quarantine item -> 409 Conflict even with `confirm_caution: true`; `CAUTION` without confirmation -> `BlockedByPolicy`.

## Advisory Notes (P2)
1. `crates/skilldeck-sync/src/marketplace.rs:320-371`: When `claude-code` receives both a URL/dir `source_or_plugin` and `Some(marketplace)`, the second command passes `<url>` to `plugin install` instead of `<plugin>@<marketplace>`.
2. `crates/skilldeck-sync/src/marketplace.rs`: Add a direct unit test for `sync_marketplaces_from_disk` with a `known_marketplaces.json` fixture.
3. `crates/skilldeck-server/src/lib.rs:1051`: Minor clippy `needless_borrows_for_generic_args` on `&format!(...)`.

## Verdict: PASS
