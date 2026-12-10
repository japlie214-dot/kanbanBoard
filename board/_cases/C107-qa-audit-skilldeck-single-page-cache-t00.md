---
id: C107
title: "QA Audit: skilldeck/single-page-cache/T002 (FAIL - P1 keydown collision)"
kind: qa
author: kb-qa
created_at: "2026-12-05T09:41:30Z"
updated_at: "2026-12-05T09:50:11Z"
tickets:
  - "skilldeck/single-page-cache/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/single-page-cache"
ticket_titles_json: "{\\\"skilldeck/single-page-cache/T002\\\": \\\"Single-page unified workbench UI with SWR cache and background refresh\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T09:41:30Z)
## Ponytail Diff
Audited raw `git diff` and new file `web/src/api/cache.ts` against `crates/skilldeck-server/src/routes.rs`:
- **API & Cache (`web/src/api/types.ts`, `client.ts`, `cache.ts`)**: `WorkbenchSnapshot` and `WorkbenchRefreshResponse` match `WorkbenchResponse` and `WorkbenchRefreshResponse` in `crates/skilldeck-server/src/routes.rs:901-928`. `localStorage` SWR hydration (`loadCachedWorkbench`, `saveCachedWorkbench`, `workbenchCacheKey`) and `formatElapsedSince` (`Temporal.Instant` / `Date.parse` + `Intl.DurationFormat`) handle missing/invalid timestamps cleanly.
- **Versions (`Cargo.toml`, `web/package.json`)**: Workspace and web package bumped cleanly to `0.3.0`.
- **Unified Page & Shell (`App.tsx`, `AppShell.tsx`, `PluginsView.tsx`, `QuarantineView.tsx`, `WorkspacesView.tsx`, `MatrixView.tsx`, `tokens.css`)**:
  - **P1 Caller / Interaction Bug in `web/src/views/MatrixView.tsx:128-155`**: Now that `MatrixView` remains mounted continuously alongside `PluginsView`, `QuarantineView`, `WorkspacesView`, and the top-layer `InspectorView` `<dialog>` (`App.tsx:320-334`), `MatrixView`'s `window.addEventListener('keydown', onKey)` only skips `INPUT | TEXTAREA | SELECT` and `driftDialogRef` / `newDialogRef`.
    1. When `InspectorView` (`inspectorDialogRef`) or `WorkspacesView` (`applyDialogRef`) is open, pressing `Enter`, `j`, `k`, or `/` (including inside `SkillEditor` CodeMirror 6 `.cm-editor` / `.cm-content` `div[contenteditable="true"]`, or on Inspector tabs/buttons) is NOT ignoredâ€”pressing `Enter` triggers `e.preventDefault(); onOpenSkill(filteredRows[selectedRowIdx].skill.slug)` (`MatrixView.tsx:148-151`), hijacking newlines/clicks and switching the inspected skill mid-edit. Note that `App.tsx:235-236` explicitly added `.cm-editor` and `inspectorDialogRef.current?.open` guards for `'r'`, but `MatrixView.tsx` missed them.
    2. Across the unified page (`AppShell` nav `<a href="#section-...">`, `PluginsView`, `QuarantineView`, `WorkspacesView`), pressing `Enter` on any focused `<button>` or `<a>` link when `filteredRows[selectedRowIdx]` exists hits `MatrixView.tsx:148-151`, calls `e.preventDefault()`, and opens the Inspector modal for `filteredRows[selectedRowIdx]` instead of activating the focused button or anchor link.
    - **Minimal fix**: In `MatrixView.tsx:129-152`, bail early if `(e.target as HTMLElement | null)?.closest('.cm-editor')` or `(e.target as HTMLElement | null)?.isContentEditable` or `document.querySelector('dialog:modal')` is present, and skip shortcut handling (especially `Enter`) when focused on interactive controls (`button, a, summary, [role="button"], [role="tab"]`).

## Testing Ladder
- **unit (`cache.ts` via Node ESM)**: PASS â€” verified `workbenchCacheKey`, `loadCachedWorkbench`, `saveCachedWorkbench`, `formatElapsedSince`.
- **typecheck (`npm --prefix web run typecheck`)**: PASS â€” `tsc --noEmit` exited 0.
- **build (`npm --prefix web run build`)**: PASS â€” `tsc -b && vite build` exited 0 (`dist/assets/index-DhUUjWVr.js`, `dist/assets/index-Bhr8ydvi.css`; 1 non-fatal CSS optimizer warning on `:target-current`, preserved in output CSS).
- **integration (`cargo test --workspace` / `cargo build --release -p skilldeck-cli`)**: n/a / deferred per parallel T001 QA coordination (`cargo` lock contention).
- **e2e (live browser DOM interaction)**: n/a (not executed; code inspection identified `MatrixView.tsx:128-155` keydown collision).

## Positive + Pluto Witness
- **Positive**: `workbenchCacheKey('project', 'p1')` -> `'skilldeck:workbench:v1:project:p1'`; `saveCachedWorkbench` -> `loadCachedWorkbench` preserves payload with `from_cache: true`; `formatElapsedSince` formats `'3s'` -> `'just now'`, `'45s'` -> `'45s ago'`, `'5m'` -> `'5m ago'`, `'2h10m'` -> `'2h 10m ago'`.
- **Pluto Negative**: `loadCachedWorkbench` on malformed JSON `'{bad json'` and incomplete payload `{ scope: 'global' }` returns `null`; `formatElapsedSince(null)` -> `'not cached yet'`, `formatElapsedSince('not-a-date')` -> `'unknown'`, future timestamp -> `'just now'`.

## Advisory Notes (P2)
1. `web/src/styles/tokens.css:90,210-214` vs `web/src/App.tsx:322`: unlayered `dialog:modal { padding: 0; }` overrides Tailwind `@layer utilities` `.p-5` on `dialog.inspector-dialog`. Move `padding: 20px` into `dialog.inspector-dialog:modal` or wrap `dialog:modal` in `@layer base`.
2. `web/src/App.tsx:53-62`: `applySnapshot` merges `prev.cached_at`, `prev.adopt_scan`, and `prev.plugins` whenever `!snap.cached_at && prev?.cached_at` without verifying `prev.scope === snap.scope && prev.project_id === snap.project_id`, which can briefly attach the prior scope's `cached_at` when switching to an uncached project scope.
3. `web/src/api/cache.ts:19`: `loadCachedWorkbench` only validates `parsed.matrix` and `parsed.health`; guarding `adopt_scan`, `plugins`, `quarantine`, `projects`, `profiles` avoids crashes on partial storage entries.
4. `web/src/styles/tokens.css:163-207`: `details.workbench-disclosure` rules are unused in `web/src/`.

## Verdict: FAIL
Rejected to `build` due to `P1` global `keydown` collision in `web/src/views/MatrixView.tsx:128-155` hijacking `Enter`/`j`/`k`/`/` inside the Inspector `<dialog>` (including CodeMirror 6 `.cm-editor`) and on buttons/links across the unified workbench page.

## Reply (kb-qa · 2026-12-05T09:50:11Z)
## Re-Audit (Ponytail Diff)
Verified all C107 P1 and P2 fixes in the working tree:
1. **`web/src/views/MatrixView.tsx:129-165` (P1 fixed)**: `onKey` now returns early for `target?.isContentEditable || target?.closest('.cm-editor, button, a, summary, [role="button"], [role="tab"]')` and `driftDialogRef.current?.open || newDialogRef.current?.open || document.querySelector('dialog:modal')`. Global `j`/`k`/`/`/`Enter` shortcuts no longer hijack CodeMirror 6, open modal dialogs (`inspectorDialogRef`, `applyDialogRef`), or focused links/buttons across the unified workbench.
2. **`web/src/styles/tokens.css:163-168` (P2 fixed)**: Added `padding: 20px;` inside `dialog.inspector-dialog:modal` and removed unused `details.workbench-disclosure` CSS rules.
3. **`web/src/App.tsx:53-66` (P2 fixed)**: `applySnapshot` now verifies `sameScope` (`prev !== null && prev.scope === snap.scope && prev.project_id === snap.project_id`) before carrying forward `prev.cached_at`, `prev.adopt_scan`, and `prev.plugins`.
4. **`web/src/api/cache.ts:19-30` (P2 fixed)**: `loadCachedWorkbench` now validates `adopt_scan`, `plugins`, `quarantine`, `projects`, and `profiles`.

## Testing Ladder
- **unit (`web/src/api/cache.ts` via Node ESM)**: PASS â€” verified partial snapshot rejection, `from_cache: true` roundtrip, and `formatElapsedSince`.
- **typecheck (`npm --prefix web run typecheck`)**: PASS â€” `tsc --noEmit` exited 0.
- **build (`npm --prefix web run build`)**: PASS â€” `tsc -b && vite build` exited 0 (`dist/assets/index-COQGXU3u.css`, `dist/assets/index-HJ-vD-cS.js`, `dist/assets/codemirror-5g_6Ijwx.js`).
- **integration (`cargo test --workspace`)**: PASS â€” 33 passed, 0 failed (`3 cli_e2e`, `9 skilldeck-core`, `5 skilldeck-lint`, `4 skilldeck-server`, `12 skilldeck-sync`).
- **release check (`cargo check --release -p skilldeck-cli`)**: PASS â€” finished `release` profile cleanly (exit 0). Note: `cargo build --release -p skilldeck-cli` compiled `skilldeck-server` and `skilldeck-cli` up to linking, where overwriting `target/release/skilldeck.exe` failed with Windows `os error 5` because `skilldeck.exe` (PID 39780) is currently running.
- **e2e (live browser DOM interaction)**: n/a (verified via static TypeScript/Vite build, backend router integration tests, and unit/witness runs).

## Positive + Pluto Witness
- **Positive**: `saveCachedWorkbench` -> `loadCachedWorkbench('project', 'p1')` restores payload with `from_cache: true`; `formatElapsedSince` -> `'5m ago'`.
- **Pluto Negative**: `loadCachedWorkbench` rejects partial snapshot `{ scope: 'global', matrix: {}, health: {} }` -> `null`.

## Advisory Notes
- Stop running `skilldeck.exe` (PID 39780) before re-running `cargo build --release -p skilldeck-cli` to overwrite `target\release\skilldeck.exe`.

## Verdict: PASS
