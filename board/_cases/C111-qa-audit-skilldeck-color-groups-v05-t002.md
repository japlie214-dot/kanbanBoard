---
id: C111
title: "QA Audit: skilldeck/color-groups-v05/T002 \u00e2\u20ac\u201d My groups default, full-row group colors, 2-dot picker"
kind: qa
author: kb-qa
created_at: "2026-12-05T10:48:59Z"
updated_at: "2026-12-05T10:48:59Z"
tickets:
  - "skilldeck/color-groups-v05/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/color-groups-v05"
ticket_titles_json: "{\"skilldeck/color-groups-v05/T002\": \"My groups default, full-row group color coding, and 2-dot contrasting + RGB picker\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T10:48:59Z)
## Ponytail Diff
Inspected `git diff` across all 7 scoped files (`Cargo.toml`, `web/package.json`, `web/src/api/grouping.ts`, `web/src/components/AppShell.tsx`, `web/src/components/SkillActionMenu.tsx`, `web/src/styles/tokens.css`, `web/src/views/MatrixView.tsx`) and searched `web/src` for residual `use_case`, `useCase`, `classifyUseCase`, `GroupColorKey`, `GROUP_COLORS`, `hashPaletteColor`, `colorForGroup`, `grp-pill`, `grp-band`, `grp-swatch`, and `0.4.0` tokens (0 matches).
- `web/src/api/grouping.ts`: removed `classifyUseCase`, `USE_CASE_COLORS`, `GroupColorKey`, `GROUP_COLORS`, `hashPaletteColor`, and `colorForGroup`; `GroupByMode` restricted to `custom | creator | origin | runtime | risk | none`; `resolveHexColor`, `pickMostContrastingColor` (Redmean perceptual distance), `normalizeWorkbenchRows`, and `groupUnifiedRows` verified.
- `web/src/styles/tokens.css`: `.grp-dynamic-badge` implements `contrast-color(var(--group-color, #64748b))` inside `@supports (color: contrast-color(red))` with `color(from var(--group-color, #64748b) xyz-d65 ...)` fallback (matching Modern Web Guidance); `.grp-colored-band`, `.grp-colored-row`, and `.rgb-wheel-dot` verified.
- `web/src/components/SkillActionMenu.tsx`: strictly 2 interactive color dots â€” Dot 1 (`button` applying `pickMostContrastingColor` vs existing groups) and Dot 2 (`label.rgb-wheel-dot` wrapping `<input type="color">`).
- `web/src/views/MatrixView.tsx`: defaults `groupBy` to `'custom'` (`My groups`), removes `Use case` mode/column/filter, applies `--group-color` across full rows (`grp-colored-row`) and group bands (`grp-colored-band` + `grp-dynamic-badge`).
- `Cargo.toml`, `web/package.json`, `web/src/components/AppShell.tsx`: version bumped to `0.5.0`.

## Testing Ladder
- **Unit (Node v26.5.0 discriminator checks on `web/src/api/grouping.ts`)**: PASS â€” verified removal of `classifyUseCase`/legacy exports, `resolveHexColor`, `pickMostContrastingColor`, `normalizeWorkbenchRows`, and all 6 `groupUnifiedRows` modes.
- **Component / Typecheck (`npm --prefix web run typecheck`)**: PASS (`tsc --noEmit`, exit 0).
- **Build (`npm --prefix web run build`)**: PASS (`tsc -b && vite build`, 1671 modules, built in 5.87s, exit 0; 0 CSS warnings on `.grp-*` or `.rgb-wheel-dot`).
- **Integration / Cargo (`cargo test --workspace`, `cargo build --release -p skilldeck-cli`)**: `n/a (deferred per caller instruction while sibling T001 runs cargo tests; T002 only bumped Cargo.toml version to 0.5.0)`.

## Positive + Pluto Witness
- **Positive**: `pickMostContrastingColor([])` -> `#3b82f6`, `['#3b82f6']` -> `#eab308`, `['#3b82f6', '#eab308']` -> `#e11d48`; `resolveHexColor('#AABBCC', 'ignored')` -> `#aabbcc`, `resolveHexColor('  ROSE ', 'ignored')` -> `#f43f5e`; `normalizeWorkbenchRows` omits `useCase` and syncs legacy + hex colors across `custom`, `creator`, `origin`, `runtime`, `risk`, `none`.
- **Pluto (Negative / Boundary)**: `normalizeWorkbenchRows(null)` -> `[]`; `resolveHexColor` on `null`, `undefined`, `''`, `'#fff'`, `'#zzzzzz'`, `'not-a-color'` falls back cleanly to valid `#rrggbb` hex via `hashPaletteHex`; `pickMostContrastingColor(['', 'invalid'])` returns valid `#rrggbb` hex without throwing or `NaN`.

## Advisory Notes (P2)
1. `web/src/api/grouping.ts:111-114`: `pickMostContrastingColor` maps `usedHexColors` through `resolveHexColor(c, '')` before filtering, so an invalid/empty string hashes to `#3b82f6` rather than being ignored; harmless for `MatrixView` callers which pre-resolve `existingGroups`.
2. `web/src/components/SkillActionMenu.tsx:135-137`: `focusGroupRef` assigns `role="menuitem"` to buttons inside the inline group form while Dot 2 `<input type="color">` uses `Tab`; minor keyboard polish.
3. `project.md` still records `version: V0.4.0` in frontmatter (outside T002 file scope).

## Verdict: PASS
