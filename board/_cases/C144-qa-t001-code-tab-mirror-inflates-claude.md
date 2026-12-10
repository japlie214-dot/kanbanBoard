---
id: C144
title: "QA T001: Code-tab mirror inflates Claude Desktop copy count"
kind: qa
author: kb-qa
created_at: "2026-12-08T06:51:04Z"
updated_at: "2026-12-08T06:51:04Z"
tickets:
  - "skilldeck/v070-polish/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/v070-polish"
ticket_titles_json: "{\"skilldeck/v070-polish/T001\": \"Claude Desktop column shows what its Code tab gets; Update says which agents it reaches\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T06:51:04Z)
## Ponytail Diff
- Scope matches the ticket: capabilities.ts, marketplaceUpdates.ts, SkillActionMenu.tsx, MatrixView.tsx, tests. The Code-tab mirror is limited to `targets` with harness `claude-desktop-code`, which is only the `claude` target (crates/skilldeck-core/src/adapters.rs:117). The `.agents` (universal_agents), Antigravity and Codex copies cannot get "via Code tab". The copilot and cursor targets that also read ~/.claude are a different case: `also_reads_targets` only matters when the target has the Desktop Code harness. The `c.runtime === 'claude-code'` branch covers plugins only.
- `agentHomeTarget` and `agentFolders` are unchanged (budget bars safe).
- `detectAgents` skips `via` cells, so Code-tab cells never create a Desktop column.

## Testing Ladder
- Prove chain: typecheck clean; `node --test web/tests/*.test.ts` 21/21 pass; vite build ok; `cargo test --workspace` all pass (exit 0).
- Unit: the new tests cover positive mirroring, the no-Desktop-column negative, and update reach. Integration/e2e: not re-run against the live daemon (no POSTs, no restart). Live GET check: n/a in this audit.

## Defect (P1, count)
- `web/src/api/capabilities.ts:102-103` (`putCell`): a via cell merged with a Desktop-own copy sets `count: prev.count + 1`, and the via cell counts itself as one. The Desktop column therefore reports 2 copies when Desktop has one own copy plus the Code-tab view. MatrixView then shows "Ã—2" and the tooltip "2 copies for Claude Desktop" (MatrixView.tsx:956-969). Test `web/tests/capabilities.test.ts` ("Desktop's own copy wins") pins `d.count === 2`, which codifies the bug.
- Same inflation with several Code-tab-visible copies (for example, ~/.claude/skills plus a plugin): Desktop shows Ã—N with no Desktop copy present.
- Spec says "Desktop's own copy wins"; the displayed count must reflect Desktop's own copies only.

## Minimal fix
- In the two via-merge branches of `putCell`, do not add the via copy to the count: the own copy keeps `count = its own count`, and a via-only cell has count 0 or 1 for display. Update the test assertion to `d.count === 1`, and add a negative that two via copies do not show Ã—2 on Desktop.

## Positive + Pluto Witness
- Positive: unslop row shows "v620163eedb35 via Code tab" under Desktop; Claude Code column unchanged; updateReach lists Antigravity as untouched.
- Witness: Code-tab-only row produces no Desktop column (detectAgents). Fails on count only.

## Advisory Notes
- The menu line can read "For Claude Code ... Not Claude Code: that copy is separate" when another Claude Code plugin copy exists. Accurate but awkward; reword optional.
- The claim that Desktop's Code tab loads ~/.claude/plugins is taken from the ticket, not verified here.

Verdict: FAIL
