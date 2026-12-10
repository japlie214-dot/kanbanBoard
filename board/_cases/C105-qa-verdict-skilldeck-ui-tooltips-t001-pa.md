---
id: C105
title: "QA Verdict: skilldeck/ui-tooltips/T001 (PASS)"
kind: qa
author: kb-qa
created_at: "2026-12-05T08:17:35Z"
updated_at: "2026-12-05T08:17:35Z"
tickets:
  - "skilldeck/ui-tooltips/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/ui-tooltips"
ticket_titles_json: "{\"skilldeck/ui-tooltips/T001\": \"Add column header hover explanations and Risk finding details\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-05T08:17:35Z)
## Ponytail Diff
- `crates/skilldeck-sync/src/plugins.rs`: Added `findings: Vec<SecurityFinding>` to `PluginSkillEntry`, populated directly from `scan_skill_dir(&skill_dir, engine, &[])` with `Vec::new()` fallback on scan error.
- `web/src/api/types.ts`: Added `findings: SecurityFinding[]` to `PluginSkillEntry`, matching `skilldeck_lint::SecurityFinding`.
- `web/src/components/ColumnHeaderHelp.tsx` + `web/src/styles/tokens.css`: Added accessible top-layer `HoverTip` (`popover="hint"` / `'auto'`, `role="tooltip"`, `aria-expanded`, `aria-controls`, Escape/blur/hover/click dismiss, viewport clamping) and `ColumnHeaderHelp` wrapper, plus `.workbench-tip { inset: auto; }`.
- `web/src/views/PluginsView.tsx` & `web/src/views/MatrixView.tsx`: Added `ColumnHeaderHelp` to all 7 `PluginsView` column headers and all 4 static `MatrixView` column headers, and wrapped `PluginsView` `Risk` `StatusPill` with `HoverTip` when `entry.findings.length > 0`.

## Testing Ladder
- `## Prove`:
  - `npm --prefix web run typecheck`: PASS
  - `npm --prefix web run build`: PASS (`tsc -b && vite build`, 1669 modules)
  - `cargo clippy --workspace --all-targets -- -D warnings`: PASS (0 warnings)
  - `cargo test --workspace`: PASS (32/32: `cli_e2e` 3, `skilldeck_core` 9, `skilldeck_lint` 5, `skilldeck_server` 3, `skilldeck_sync` 12)
- `unit`: PASS (`skilldeck_sync::plugins::tests::discovers_plugins_across_claude_desktop_code_and_antigravity_readonly`, `skilldeck_lint` 5 tests)
- `integration`: PASS (`skilldeck_server` 3 tests + live `skilldeck.exe --json plugins` smoke run over 25 local plugin skills)
- `component`: n/a (no Vitest/DOM test runner configured in `web/package.json`; verified via `tsc` + `vite build`)
- `e2e`: PASS (`cli_e2e` 3/3; headless browser DOM click-through not executed)

## Positive + Pluto Witness
- Positive: Live `skilldeck.exe --json plugins` returned `findings` matching `SecurityFinding` for flagged skills (`unslop`: `risk_grade=high`, `findings_count=2`, `rule_id=script.dynamic_eval`, `rel_path=scripts/snapshot.mjs`) and `[]` for clean skills.
- Pluto Negative: `scan_skill_dir` error fallback yields `(Severity::Clean, 0, Vec::new())`; `HoverTip` handles SSR, detached popover calls, viewport edge clamping, and unmount timer/listener cleanup; existing path-traversal and localhost-guard security tests pass.

## Advisory Notes (P2)
- `crates/skilldeck-sync/src/plugins.rs:612`: Unit test uses only clean plugin fixtures; adding a flagged fixture asserting `findings.len() > 0` would lock the new field in unit tests.
- `web/src/components/ColumnHeaderHelp.tsx:108-138`: Combining `onFocus={showTip}` with an `onClick` toggle on the same button may toggle closed immediately if a touch/pointer environment dispatches `focus` before `click` synchronously.
- Release binary rebuild (`cargo build --release -p skilldeck-cli`) and UI restart from N3 were outside `## Prove` and left to the caller.

Verdict: PASS
