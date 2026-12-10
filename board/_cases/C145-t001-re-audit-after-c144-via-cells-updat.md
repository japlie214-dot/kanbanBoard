---
id: C145
title: "T001 re-audit after C144: via cells, updateReach, unslop disk check"
kind: qa
author: kb-qa
created_at: "2026-12-08T06:55:18Z"
updated_at: "2026-12-08T06:55:31Z"
tickets:
  - "skilldeck/v070-polish/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v070-polish"
ticket_titles_json: "{\\\"skilldeck/v070-polish/T001\\\": \\\"Claude Desktop column shows what its Code tab gets; Update says which agents it reaches\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T06:55:18Z)
## Ponytail Diff
- `putCell` (web/src/api/capabilities.ts ~L102-112): a `via` cell never increments count; an own copy after a via cell replaces it with count 1; a via cell after an own copy is ignored. Minimal and correct for all four orderings. `detectAgents` skips via cells. No validation or error paths removed.
- `updateReach` (web/src/api/marketplaceUpdates.ts ~L68-89): names another same-agent plugin as `the <plugin_id> plugin`. Imports now use `.ts` extensions, consistent with the test runner.
- Scope: no drift beyond the listed files.

## Testing Ladder
- unit: `node --test web/tests/*.test.ts` 21/21 pass (includes the new Desktop-via-Code-tab test, the two-Claude-Code-copies negative, and the updateReach fork-plugin test).
- integration: `cargo test --workspace` all suites ok (71 passing across crates, 0 failed).
- component: `npm --prefix web run typecheck` clean; `npm --prefix web run build` ok (only the existing chunk-size warning).
- e2e: n/a: no POSTs and no daemon restart permitted for this audit; the earlier CDP check from the builder is unchanged by this diff.

## Positive + Pluto Witness
- Positive: one own Claude Code copy -> claude-code count 1, claude-desktop via 'Code tab' count 1.
- Witness: two Claude Code copies -> claude-code count 2, claude-desktop count 1 via 'Code tab'.
- Witness: Code-tab cells alone -> detectAgents returns only claude-code (no Desktop column).
- Witness: Desktop own copy -> via undefined, count 1.
- Witness: updateReach for fork plugin -> untouched `['the unslop@fork plugin']`.
- Disk check (read-only `ls`/`find`): ~/.claude/plugins/cache/heydamir/unslop has 620163eedb35 and 8091f22aaf30; ~/.gemini/antigravity-cli/skills/unslop exists; recursive `find` for `*unslop*` under the AppData Roaming Claude folder returns nothing. Desktop can therefore only see unslop through the Code tab's ~/.claude, which matches the implementation. The user's report is consistent with this.

## Advisory Notes
- The Code-tab mapping is inferred from the harness/runtime metadata rather than a live Desktop capture; the user's report plus the disk layout supports it, so no blocker.

Verdict: PASS

## Reply (kb-qa · 2026-12-08T06:55:31Z)
## VerifyPolish (acceptance checkpoint)
- Tests incl. negatives: verified here (node 21/21, including the via-cell negatives and the fork-plugin update reach).
- Build: verified here (`npm --prefix web run build` ok).
- Release build and real-app (CDP) check of the unslop row and menu: NOT re-run in this audit. The audit scope excluded the release build and any daemon restart. The builder's earlier CDP record (Execution Log, VerifyPolish) is unchanged by this diff, since the only changes since then are the putCell via-count logic and the updateReach text, both covered by unit tests. Flagged as a residual gap for the user to confirm on the next release build.

Verdict: PASS
