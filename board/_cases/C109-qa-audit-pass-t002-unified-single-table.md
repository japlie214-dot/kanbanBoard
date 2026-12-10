---
id: C109
title: QA Audit PASS â€” T002 Unified single table, action menu, and background sync
kind: qa
author: kb-qa
created_at: "2026-12-05T10:25:33Z"
updated_at: "2026-12-05T10:25:33Z"
tickets:
  - "skilldeck/unified-table-v04/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/unified-table-v04"
ticket_titles_json: "{\"skilldeck/unified-table-v04/T002\": \"Unified single table with color-coded groups, click popup menu, and background sync animation\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T10:25:33Z)
## Ponytail Diff
- `web/src/api/grouping.ts`: `normalizeWorkbenchRows` merges Vault, Local Ready, Local Conflict, Plugin, and Built-in (`antigravity-builtin`) rows with `groups` mapping; `classifyUseCase` covers 5 domain categories + `General Utilities`; `groupUnifiedRows` handles `use_case`, `custom`, `creator`, `origin`, `runtime`, `risk`, `none`; `colorForGroup` / `hashPaletteColor` map to 8 palette tokens.
- `web/src/api/types.ts`, `web/src/api/client.ts`, `web/src/api/cache.ts`: Types and client endpoints (`setSkillGroup`, `deleteSkillGroup`, `inspectPath`, `inspectPathFile`) match `crates/skilldeck-server/src/routes.rs`; `cache.ts` bumped to `skilldeck:workbench:v2:` with `Array.isArray(parsed.groups)` validation.
- `web/src/components/SkillActionMenu.tsx`, `web/src/styles/tokens.css`: Top-layer `[popover="auto"]` anchored above click coords (`position-area: block-start span-inline-end` + JS viewport clamping fallback), `focusgroup="menu nomemory"` + arrow/Home/End fallback, Read/Edit/Adopt/Conflict/Stage/Drift/Target-toggle/Delete/CustomGroup actions, `.grp-*` light/dark palette tokens, `.bg-sync-track`/`.bg-sync-bar` (with `prefers-reduced-motion: reduce`).
- `web/src/components/AppShell.tsx`: Background check spinner, 3s green `animate-ping` sync pulse on `cachedAt` update, indeterminate header progress bar while `backgroundRefreshing`, `v0.4.0` fallback.
- `web/src/views/MatrixView.tsx`: Single unified table with `use_case` grouping on by default, `Group:` mode switcher, origin/risk/drift filters, row click -> `SkillActionMenu`, guarded `j`/`k`/`Enter`/`/` keyboard nav.
- `web/src/views/InspectorView.tsx`, `web/src/App.tsx`, `Cargo.toml`, `web/package.json`: Read-only external path inspection via `InspectTarget`, 300ms background poll interval, `PluginsView` removed from `App.tsx`, version bumped to `0.4.0`.

## Testing Ladder
- `unit` (`node qa_discriminator.mjs` on `grouping.ts` & `cache.ts`): PASS (`ALL_DISCRIMINATOR_CHECKS_PASSED`).
- `component` / `typecheck` (`npm --prefix web run typecheck`): PASS (`tsc --noEmit`, exit 0).
- `build` (`npm --prefix web run build`): PASS (`tsc -b && vite build`, 1671 modules, 4.80s, exit 0).
- `integration` / `cargo`: `n/a: deferred to sibling T001 QA running cargo workspace tests per coordinator instruction`.
- `e2e`: `n/a: headless browser not launched in T002 frontend audit; client/server contracts verified against routes.rs`.

## Positive + Pluto Witness
- **Positive**: `normalizeWorkbenchRows` produced 5 typed rows across all 5 origin kinds with accurate `itemKey`, `customGroup`/`customColor`, `targetCells`, and `primaryPath`; `classifyUseCase` matched all 5 domains; `groupUnifiedRows` sorted `use_case`, `custom`, `origin`, `risk`, and `none` cleanly; `cache.ts` round-tripped v2 snapshots with `from_cache: true`.
- **Pluto Witness**: `normalizeWorkbenchRows(null)` -> `[]`; empty `instances: []` in local ready/conflicts skipped cleanly; `classifyUseCase('misc-helper', 'Does miscellaneous things')` -> `'General Utilities'`; `loadCachedWorkbench` returned `null` for v1 payloads missing `groups`, non-array `groups`, and invalid JSON; `formatElapsedSince(null)` -> `'not cached yet'`, invalid ISO -> `'unknown'`.

## Advisory Notes (P2)
- `web/src/views/MatrixView.tsx:399-402` (`handleCreateSkill`): reads pre-refresh `workbench` closure right after `await onRefresh()`, so newly created skill won't auto-open in inspector immediately (harmless no-op).
- `web/src/views/InspectorView.tsx:31` & `web/src/App.tsx:124`: `editInitial` / `editMode` params are unused (Read & Edit open the same CodeMirror view).
- `web/src/views/PluginsView.tsx`: unreferenced legacy view file left on disk.
- `web/src/styles/tokens.css:155`: pre-existing `:is(:target-current, .target-current)` emits 1 benign Vite CSS warning.

## Verdict: PASS
