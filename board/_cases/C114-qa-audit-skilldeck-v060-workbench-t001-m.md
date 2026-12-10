---
id: C114
title: "QA Audit: skilldeck/v060-workbench/T001 (M1)"
kind: qa
author: kb-qa
created_at: "2026-12-07T02:10:34Z"
updated_at: "2026-12-07T02:24:47Z"
tickets:
  - "skilldeck/v060-workbench/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v060-workbench"
ticket_titles_json: "{\\\\\\\"skilldeck/v060-workbench/T001\\\\\\\": \\\\\\\"M1: Popover/scroll fixes, dead-file cleanup, DB v4 & Plugin Metadata + Inspector\\\\\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T02:10:34Z)
## Ponytail Diff
- `SkillActionMenu.tsx` + `tokens.css`: Removed broken `@supports (position-area)` early return and `0x0` `<span>` anchor; replaced with `triggerEl.getBoundingClientRect()` fixed positioning clamped to viewport (`margin=12`, `headerSafeTop=58`) and capture-phase `scroll`/`resize` listeners.
- `AppShell.tsx`: Removed `h-screen w-screen overflow-hidden` root scroll trap; switched to `min-h-dvh w-full` with sticky rail/header, document-level `IntersectionObserver` scrollspy (`#section-inventory`, `#section-security`, `#section-quarantine`), inline project registry, and dismissible legacy vault notice.
- Dead file cleanup: Deleted `PluginsView.tsx`, `WorkspacesView.tsx`, `assets/logo.png`, `web/tsconfig.tsbuildinfo`, `crates/skilldeck-sync/src/{adopt,codex,drift,git_exclude}.rs`, `crates/skilldeck-core/src/lockfile.rs` with zero stale imports left behind.
- Core/DB/Discovery/UI: Added `MIGRATION_4_SQL` (`plugins`, `scan_runs`, `scan_findings`, `quarantine_entries`, `tool_versions`, dropped `profiles`), `tools_dir()`/`runner_dir()`/`has_legacy_vault_store()`, `LlmConfig`, `inventory.rs`, expanded `plugins.rs` across `cc`/`agy`/`codex`/`cursor` + `PluginComponentCounts`, `/api/v1/inventory`, `/api/v1/inventory/diff`, `/api/v1/quarantine/{git,markdown,purge}`, `Group: Plugin`, `Version Drift`/`Content Diff` pills, `SecurityView`, 30d TTL `QuarantineView`, and read-only `InspectorView`.

## Testing Ladder
- **unit**:
  - `npm --prefix web run typecheck` -> PASS (exit 0)
  - `node --test web/tests/grouping.test.ts` -> PASS (2/2 tests passed)
  - `cargo test -p skilldeck-core -p skilldeck-lint -p skilldeck-sync` -> PASS (10 + 5 + 9 = 24 tests passed)
- **integration**:
  - `cargo test -p skilldeck-server` -> PASS (5/5 tests passed)
  - Gap: `/api/v1/inventory/diff` and `/api/v1/inspect` on a plugin bundle `root_path` lack server integration test coverage.
- **component**:
  - `npm --prefix web run build` -> PASS (`tsc -b && vite build`, 1671 modules)
- **e2e**:
  - `cargo test -p skilldeck-cli --test cli_e2e` -> PASS (3/3 tests passed)

## Positive + Pluto Witness
- Positive: `grouping.test.ts` verifies multi-runtime merging on `(slug, creator)`, Version Drift vs Content Diff classification, and `PluginBundleEntry` attachment; `plugins.rs` tests `claude-desktop`, `claude-code`, `antigravity`, `codex`, `cursor`; `cli_e2e.rs` tests markdown quarantine roundtrip; `skilldeck-server` tests `/api/v1/quarantine/markdown`, `/api/v1/inventory`, `/api/v1/workbench`, `/api/v1/groups`, `/api/v1/inspect`.
- Pluto Negative: `localhost_guard_blocks_dns_rebinding_and_csrf`, `quarantine_endpoints_block_path_traversal`, `cli_rejects_relative_skilldeck_home_with_exit_code_2`, `cli_lint_blocks_high_risk_skill_without_mutating_files`, `grouping.test.ts` negative collision test (same slug, different creator kept separate), `groups_and_inspect_endpoints_enforce_policy_and_persist` (outside path -> 409, `../` file traversal -> 400).
- **Proven P1 Caller Bug (`Inspect plugin manifest` broken for plugin bundles)**:
  - `web/src/views/MatrixView.tsx:523-539` renders an `"Inspect plugin manifest"` button on `Group: Plugin` bucket headers that calls `onInspectSkill(firstRow, { path: bundle.root_path, originLabel: 'Plugin bundle (...)', initialTab: 'manifest' })`.
  - `crates/skilldeck-server/src/routes.rs:812-818` and `853-859` (`is_allowed_skill_dir`) explicitly allow `bundle.root_path`, **but** `crates/skilldeck-server/src/routes.rs:891-895` (`inspect_skill_path`) immediately rejects any directory lacking `<dir>/SKILL.md` with `404 NotFound("SKILL.md not found")`.
  - Furthermore, `web/src/views/InspectorView.tsx:36-55` unconditionally requests `api.inspectPathFile(path, 'SKILL.md')` in parallel with `api.inspectPath(path)` and provides no error state or close button when `inspect` is `null` (`InspectorView.tsx:81-87`).
  - Because plugin bundles store skills under `skills/<slug>/SKILL.md` rather than at `bundle.root_path/SKILL.md`, clicking **"Inspect plugin manifest"** 404s on both requests and traps the modal on `"Loading <slug>â€¦"`.
  - **Minimal fix**: Support plugin bundle `root_path` in `inspect_skill_path` (when `dir` has a plugin manifest like `.claude-plugin/plugin.json` / `.codex-plugin/plugin.json` / `.cursor-plugin/plugin.json` / `gemini-extension.json` / `plugin.json` without a root `SKILL.md`, return bundle metadata/files/findings or fall back cleanly), load `meta` before picking `activeFile` (`SKILL.md` if present, else manifest/`meta.files[0]`) in `InspectorView.tsx` (plus error state + Close button), and add a server integration test in `crates/skilldeck-server/src/lib.rs` covering `/api/v1/inspect` on a plugin bundle `root_path` and `/api/v1/inventory/diff`.

## Advisory Notes (P2)
- `web/src/components/SkillActionMenu.tsx:80-200`: `useLayoutEffect` runs `place()` before `useEffect` calls `pop.showPopover()`, so on the initial synchronous layout pass `pop.getBoundingClientRect()` is `0x0` until the `requestAnimationFrame` callback runs. Calling `showPopover()` inside `useLayoutEffect` before `place()` eliminates the 1-frame jump.
- `web/src/styles/tokens.css:155-165`: Unused `.workbench-scroll-nav a:is(:target-current, .target-current)` triggers a Vite CSS optimizer warning during `npm --prefix web run build`.
- `crates/skilldeck-core/src/db.rs:1493-1497`: `migrations_validate_cleanly` only migrates an empty in-memory DB; consider adding a v3->v4 migration test with seeded `profiles`/`projects`/`projections` rows.
- `crates/skilldeck-cli/src/main.rs:431-435`: `skilldeck project add <path> --name <n>` mutates `rec.name` after `ensure_project` already inserted into SQLite.

## Verdict: FAIL
Rejected to `build` due to the proven P1 caller bug on `"Inspect plugin manifest"` (`MatrixView.tsx:529-533` -> `InspectorView.tsx:38-55` -> `routes.rs:891-895`) and missing server integration test coverage for bundle inspection and `/api/v1/inventory/diff`.

## Reply (kb-qa · 2026-12-07T02:24:40Z)
## Re-Audit Ponytail Diff
- `crates/skilldeck-server/src/routes.rs:885-1079`: `inspect_skill_path` now supports both `SKILL.md` directories and plugin bundle roots (via `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `.codex-plugin/plugin.json`, `plugin.json`, `gemini-extension.json`, `skills/*/SKILL.md`, or registered bundle root), returning synthesized bundle metadata, full file list, and Stage 1 scan report.
- `web/src/views/InspectorView.tsx:37-132`: Sequentially loads `api.inspectPath` before selecting the preferred manifest file (when `initialTab === 'manifest'`) or `SKILL.md` / `meta.files[0]`, adds `cancelled` cleanup, and exposes an error banner + `Close` button while loading or on failure.
- `crates/skilldeck-server/src/lib.rs:702-782`: Added live router integration tests covering `/api/v1/inspect` on a plugin bundle root without `SKILL.md`, `/api/v1/inspect/file?rel_path=.claude-plugin/plugin.json`, and `/api/v1/inventory/diff`.
- P2 fixes verified:
  - `web/src/components/SkillActionMenu.tsx:146-200`: `pop.showPopover()` moved into `useLayoutEffect` prior to `place()`.
  - `web/src/styles/tokens.css`: Removed dead `.workbench-scroll-nav` rule (0 Vite CSS warnings).
  - `crates/skilldeck-core/src/db.rs:1671-1700`: Added `migrations_upgrade_from_v3_with_legacy_rows` testing seeded `profiles` + `projects` upgrade through `MIGRATION_4_SQL`.
  - `crates/skilldeck-cli/src/main.rs:431-518`: `ensure_project` now accepts `explicit_name: Option<&str>` so `--name` is persisted on insert.

## Testing Ladder
- **unit**: `npm --prefix web run typecheck` (exit 0), `node --test web/tests/grouping.test.ts` (2/2 pass), `cargo test -p skilldeck-core -p skilldeck-lint -p skilldeck-sync` (11 + 5 + 9 = 25 pass)
- **integration**: `cargo test -p skilldeck-server` (5/5 pass, now exercising plugin bundle `/api/v1/inspect` and `/api/v1/inventory/diff`)
- **component**: `npm --prefix web run build` (exit 0, 1671 modules, 0 CSS warnings)
- **e2e**: `cargo test -p skilldeck-cli --test cli_e2e` (3/3 pass)

## Positive + Pluto Witness
- Positive: Plugin bundle root inspection returns manifest metadata (`demo-bundle`, `Plugin Author`, `1.2.3`), `/api/v1/inspect/file` serves `.claude-plugin/plugin.json`, `/api/v1/inventory/diff` returns structured diff (`has_changes: true`), and seeded v3->v4 SQLite migration preserves `projects` while dropping `profiles`.
- Pluto Negative: Outside-directory inspection blocked (`409 CONFLICT`), `../` file traversal blocked (`400 BAD_REQUEST`), DNS rebinding/CSRF blocked (`403 FORBIDDEN`), zip-slip/decompression bombs blocked, relative `SKILLDECK_HOME` rejected (`exit 2`), high-risk lint blocked (`exit 5`), and same-slug/different-creator rows kept separate.

## Advisory Notes
None remaining.

## Verdict: PASS

## Reply (kb-qa · 2026-12-07T02:24:47Z)
### Acceptance Checkpoint Verification
- `FixLayoutAndDeadFiles`: Verified dead files deleted (`PluginsView.tsx`, `WorkspacesView.tsx`, `assets/logo.png`, `web/tsconfig.tsbuildinfo`, `adopt.rs`, `codex.rs`, `drift.rs`, `git_exclude.rs`, `lockfile.rs`), `AppShell.tsx` uses sticky document scroll (`min-h-dvh w-full`), and `SkillActionMenu.tsx` clamps viewport coordinates via `triggerEl.getBoundingClientRect()`.
- `CoreAndDiscovery`: Verified `MIGRATION_4_SQL`, `tools_dir()` / `runner_dir()` / `has_legacy_vault_store()`, `LlmConfig`, `inventory.rs`, and expanded `plugins.rs` across `cc`/`agy`/`codex`/`cursor`.
- `InventoryAndInspectorUI`: Verified `/api/v1/inventory`, `/api/v1/inventory/diff`, `/api/v1/quarantine/{git,markdown,purge}`, `Group: Plugin`, `Version Drift`/`Content Diff`, `SecurityView`, 30-day TTL `QuarantineView`, and read-only `InspectorView` (including plugin bundle root inspection).
- `VerifyM1` (ACCEPTANCE): Verified `npm --prefix web run typecheck` (exit 0), `node --test web/tests/grouping.test.ts` (2/2 pass), `npm --prefix web run build` (exit 0, 0 CSS warnings), and `cargo test --workspace` (33/33 pass).

Verdict: PASS
