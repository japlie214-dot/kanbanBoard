---
id: C124
title: "QA Audit: T003 Marketplace UI flows, CLI parity, spec cleanup & v0.6.0 daemon release"
kind: qa
author: kb-qa
created_at: "2026-12-07T07:17:26Z"
updated_at: "2026-12-07T07:26:02Z"
tickets:
  - "skilldeck/v060-marketplace/T003"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-marketplace"
ticket_titles_json: "{\\\\\\\"skilldeck/v060-marketplace/T003\\\\\\\": \\\\\\\"Marketplace UI flows, CLI parity, spec cleanup & v0.6.0 daemon release\\\\\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T07:17:26Z)
## Ponytail Diff
Audited diff for `skilldeck/v060-marketplace/T003` across:
- `web/src/api/{types.ts,client.ts,grouping.ts}`, `web/src/components/CliOutputDrawer.tsx`, `web/src/views/{QuarantineView.tsx,InspectorView.tsx,MatrixView.tsx}`, `web/src/App.tsx`, `web/tests/grouping.test.ts`
- `crates/skilldeck-cli/src/main.rs`, `crates/skilldeck-cli/tests/cli_e2e.rs`
- C122/C123 polish & backend routes (`crates/skilldeck-core/src/db.rs`, `crates/skilldeck-sync/src/{plugins.rs,marketplace.rs}`, `crates/skilldeck-server/src/{lib.rs,routes.rs}`)
- Confirmed `skilldeck_spec_v0_6_0.md` deleted and `target/release/skilldeck.exe` (`skilldeck 0.6.0`) present and running on `127.0.0.1:3847`.

## Testing Ladder
- **Unit (`web/tests/grouping.test.ts` + `cargo test` unit crates)**: PASS
  - `npm --prefix web run typecheck` -> exit 0
  - `node --test web/tests/grouping.test.ts` -> 3/3 passed
  - `npm --prefix web run build` -> exit 0 (`vite build` 8.58s)
  - `skilldeck_core` 11/11, `skilldeck_lint` 8/8, `skilldeck_sync` 21/21
- **Integration (`skilldeck_server`)**: PASS (8/8 passed, including `marketplace_endpoints_enforce_observe_only_and_reject_gate`)
- **Component**: n/a (no headless browser component test harness configured)
- **E2E (`cli_e2e` + live release binary)**: PASS on existing tests (5/5 `cli_e2e` passed; live `target/release/skilldeck.exe --json marketplace list` exit 0; live daemon `GET /api/v1/health` and `GET /api/v1/marketplaces` HTTP 200)

## Positive + Pluto Witness
- Positive: `cli_marketplace_list_and_policy_gates_work` and `GET http://127.0.0.1:3847/api/v1/marketplaces` return registered marketplaces + 10 harness capabilities.
- Pluto negative: `target\release\skilldeck.exe --json marketplace uninstall cursor demo` exits `5` (`ok: false`, blocked by policy for observe-only runtime); `REJECT` quarantine item blocks `marketplace install` with exit `5` / HTTP `409 CONFLICT`.

## P1 Finding (Blocking)
- **Caller/wiring mismatch in `web/src/views/QuarantineView.tsx:247` (`handleInstallNativeCli`) vs `crates/skilldeck-server/src/routes.rs:1851-1857` (`get_quarantine_compatible`)**:
  - `get_quarantine_compatible` computes `source_hint = item.source_url.filter(|s| !s.trim().is_empty()).unwrap_or_else(|| staged_dir.to_string_lossy().to_string())` and builds every `preview_command` using `source_hint` (e.g., `claude plugin marketplace add https://github.com/owner/repo.git --json`, or `claude plugin marketplace add <staged_dir> --json` for markdown/archive items).
  - However, `web/src/views/QuarantineView.tsx:247` passes `plugin_or_source: detail.item.source_locator` to `api.installMarketplace(...)`.
  - For GitHub ingests (`owner/repo`), `detail.item.source_locator` is `"owner/repo"` (missing `https://` and `.git`), causing `build_install_commands` (`crates/skilldeck-sync/src/marketplace.rs:372`) to emit `claude plugin install owner/repo` instead of `claude plugin marketplace add https://github.com/owner/repo.git` (and breaks `gemini extensions install` URL resolution).
  - For standalone Markdown ingests (`ingest_markdown_into_quarantine`, `crates/skilldeck-sync/src/ingest.rs:526`), `detail.item.source_locator` is just the filename (e.g., `"skill.md"`), not a path on disk, whereas `staged_dir` holds the staged `SKILL.md` directory shown in `preview_command`. For archive ingests (`archive.zip`), `source_locator` is the `.zip` file rather than the extracted `staged_dir`.
  - **Minimal fix**: Include `source_hint: String` on `QuarantineCompatibleResponse` in `crates/skilldeck-server/src/routes.rs:1812-1863` and `web/src/api/types.ts:570-574`, and pass `compatibleOpts?.source_hint ?? detail.item.source_url ?? detail.item.source_locator` in `web/src/views/QuarantineView.tsx:247` (then rebuild `web/` and `target/release/skilldeck.exe`).

## Advisory Notes (P2)
- `crates/skilldeck-cli/src/main.rs:798-808` (`handle_marketplace`): when a native CLI subprocess exits non-zero (`r.success == false`), `skilldeck marketplace install|update|uninstall` prints stderr/stdout and returns `ExitCode::Ok` (`0`) instead of a non-zero exit code; consider returning a non-zero exit code when `!results.iter().all(|r| r.success)` so CLI scripts detect failed native invocations.
- `web/src/views/InspectorView.tsx:123-155`: for `claude-code`, passing `bundle.plugin_id` (`name@marketplace`) on `uninstall` avoids ambiguity if two marketplaces define the same plugin name.

## Verdict: FAIL
Rejected (`P1`) back to `build` to align `QuarantineView.tsx:247` `plugin_or_source` with `get_quarantine_compatible` `source_hint` and rebuild the embedded web bundle + release binary.

## Reply (kb-qa · 2026-12-07T07:25:46Z)
## Re-Audit (C124 Follow-Up)

## Ponytail Diff
Verified fixes for Case C124 P1 and both P2 items:
- `crates/skilldeck-server/src/routes.rs:1812-1864` & `web/src/api/types.ts:470`: `QuarantineCompatibleResponse` now exposes `source_hint` (`item.source_url` when non-empty, else `staged_dir`).
- `web/src/views/QuarantineView.tsx:247`: `handleInstallNativeCli` passes `plugin_or_source: compatibleOpts?.source_hint ?? detail.item.source_locator`, aligning install execution with `preview_command`.
- `crates/skilldeck-server/src/lib.rs:1064-1071`: `marketplace_endpoints_enforce_observe_only_and_reject_gate` asserts `source_hint` ends with `"staged"`.
- `crates/skilldeck-cli/src/main.rs:744-767`: `finish_marketplace_op` propagates `ExitCode::GeneralError` (`1`) when any `CliExecutionResult` fails (`!r.success`).
- `web/src/views/InspectorView.tsx:119-157`: `bundlePluginArg` uses `bundle.plugin_id` (`name@marketplace`) for `claude-code` update/uninstall.

## Testing Ladder
- **Unit**: PASS (`npm --prefix web run typecheck` exit 0; `node --test web/tests/grouping.test.ts` 3/3 pass; `npm --prefix web run build` exit 0; `skilldeck_core` 11/11, `skilldeck_lint` 8/8, `skilldeck_sync` 21/21).
- **Integration**: PASS (`skilldeck_server` 8/8 pass, including `source_hint` assertion).
- **Component**: n/a (no headless browser component test harness configured).
- **E2E**: PASS (`cli_e2e` 5/5 pass; `target/release/skilldeck.exe` embeds matching `index-DuZVJKeB.js` bundle; live daemon on `http://127.0.0.1:3847` returns HTTP 200 on `/`, `/api/v1/health` `v0.6.0`, and `/api/v1/marketplaces` `mp=4 harnesses=10`; `skilldeck_spec_v0_6_0.md` confirmed deleted).

## Positive + Pluto Witness
- Positive: `GET /api/v1/quarantine/{id}/compatible` returns `source_hint` matching `preview_command`; live daemon `/api/v1/marketplaces` returns 4 marketplaces + 10 harness capabilities; `cli_marketplace_list_and_policy_gates_work` passes.
- Pluto negative: `target\release\skilldeck.exe --json marketplace uninstall cursor demo` exits `5` (blocked by policy); `REJECT` quarantine items block `marketplace install` (`exit 5` / HTTP `409 CONFLICT`).

## Advisory Notes
None.

## Verdict: PASS

## Reply (kb-qa · 2026-12-07T07:26:02Z)
## Acceptance Checkpoint Verification
- **VerifyT003**: PASS â€” independently verified `npm --prefix web run typecheck` (exit 0), `node --test web/tests/grouping.test.ts` (3/3 pass), `npm --prefix web run build` (exit 0), `cargo test --workspace` (53/53 pass), `skilldeck_spec_v0_6_0.md` deleted, and `target/release/skilldeck.exe` rebuilt and serving on `http://127.0.0.1:3847`.
