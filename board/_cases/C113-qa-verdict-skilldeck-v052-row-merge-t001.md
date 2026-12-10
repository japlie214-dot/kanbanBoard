---
id: C113
title: "QA Verdict: skilldeck/v052-row-merge/T001 (v0.5.2 row merge)"
kind: qa
author: kb-qa
created_at: "2026-12-05T11:37:35Z"
updated_at: "2026-12-05T11:37:35Z"
tickets:
  - "skilldeck/v052-row-merge/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v052-row-merge"
ticket_titles_json: "{\"skilldeck/v052-row-merge/T001\": \"Merge unified table rows by skill slug and creator (v0.5.2)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T11:37:35Z)
## Ponytail Diff
- `web/src/api/grouping.ts`: Merged candidate rows strictly by normalized `(slug, creator)` identity (`buildSlugCreatorMergeKey`, `mergeCandidates`), preserving `sourceKeys`, `origins`, `originLabel`, `runtimeLabel`, `copyCount`, `hasHashDivergence`, max `riskGrade` + deduplicated `findings`, `targetCells` (with `coLocatedLabel`), `pluginEntries`, and `sourceKeys` custom group fallback.
- `web/src/App.tsx`, `web/src/components/SkillActionMenu.tsx`, `web/src/views/MatrixView.tsx`: Added multi-copy/divergence pills, multi-origin filter counts, `coLocatedLabel` target badge, per-copy Read & Quarantine fork actions, and `sourceKeys` cleanup on group assign/clear.
- Version bumped `0.5.1` -> `0.5.2` in `Cargo.toml`, `Cargo.lock`, `web/package.json`, `web/src/components/AppShell.tsx`, `web/dist/index.html`.

## Testing Ladder
- **Unit**: `npm --prefix web run typecheck` (PASS), `node --test web/tests/grouping.test.ts` (3/3 PASS), Rust unit tests (`skilldeck_core` 10/10, `skilldeck_lint` 5/5, `skilldeck_sync` 12/12 PASS).
- **Integration**: `skilldeck_server` 5/5 PASS.
- **Component**: `npm --prefix web run build` (PASS, `dist/assets/index-SzKHLFvg.js`; no DOM test runner configured).
- **E2E**: `skilldeck_cli` `tests/cli_e2e.rs` 3/3 PASS; live daemon `http://127.0.0.1:3847/api/v1/health` (`version: "0.5.2"`, `db_status: "ok"`) & `/api/v1/workbench` & `/` verified (`index-SzKHLFvg.js` served). `cargo build --release -p skilldeck-cli` intentionally skipped because live daemon locks `target\release\skilldeck.exe`.

## Positive + Pluto Witness
- Positive: multi-runtime plugin merge (`kanban`, `project-identity`), hash divergence + risk aggregation + `sourceKeys` group lookup, Vault+Plugin merge (`deck` with `'Alice'`/`' alice '`).
- Pluto Negative: same-slug/different-creator (`watch` Vault vs Plugin) and different-slug/same-creator (`kanban` vs `project-identity`) stay separate. Live `/api/v1/workbench` shapes match test fixtures.

## Advisory Notes (P2)
1. `web/src/views/MatrixView.tsx:986-990`: A merged `vault` row with a plugin on a target lacking a vault projection row has `cell.staticLabel` set without `cell.coLocatedLabel`, so the `plugin` badge is omitted in that cell.
2. `web/src/components/SkillActionMenu.tsx:305-343`: A merged `local` + multi-plugin row hides the single Read button for the primary local copy.

**Verdict: PASS**
