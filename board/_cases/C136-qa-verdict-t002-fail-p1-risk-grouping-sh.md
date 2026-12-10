---
id: C136
title: "QA verdict T002: FAIL (P1, risk grouping shows unscanned MCP servers as clean)"
kind: qa
author: kb-qa
created_at: "2026-12-08T04:51:06Z"
updated_at: "2026-12-08T04:51:06Z"
tickets:
  - "skilldeck/capability-view/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/capability-view"
ticket_titles_json: "{\"skilldeck/capability-view/T002\": \"Restore the full inventory app and evolve it: agent columns, MCP rows, grouping, menu, sticky header\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T04:51:06Z)
## Ponytail Diff
- MatrixView.tsx (869 lines) vs 33650a5 (1004 lines): feature keywords match. Action menu, 7 group-by modes (custom, plugin, creator, origin, runtime, risk, flat), collapsible group headers, plugin bundle info, Drift/Diffs/copies badges, overlap warnings, budget bars, j/k/Enter, search, filter chips, show-all switch all present. Marketplaces panel is mounted on the Vet page (App.tsx:317), which is the deliberate move.
- SkillActionMenu.tsx diff is additive: an MCP branch that shows registrations (command or URL, env/header NAMES with "values hidden", source file). Groups and color assignment sit outside the ternary, so they still work for MCP rows.
- capabilities.ts: detectAgents counts a column only from a detected single-owner folder or a non-local cell. Shared ~/.agents/skills local copies do not invent columns. Honest.

## Testing Ladder
- Prove chain (typecheck, node --test grouping+capabilities, vite build, cargo test --workspace): all exit 0. cargo: 5+12+9+8+31 passed, 0 failed.
- unit: covered by the Prove chain. integration: n/a (no new seam beyond the existing GET). component: n/a (no component test in Prove). e2e: not re-run here; the ticket's CDP sticky-header claim is not re-verified.
- Live read-only GET /api/v1/mcp-servers: 10 entries in data.servers. Field names only: no env/header value fields exist, and 33 args/url/command fields have 0 secret-shaped matches.

## Positive + Pluto Witness
- Negative (defect): grouping.ts mcpToUnifiedRows sets riskGrade: 'clean' for every MCP row. groupUnifiedRows case 'risk' (grouping.ts:720-721) keys on r.riskGrade. So unscanned servers land under the "clean" risk group, while the row itself shows "not scanned" (MatrixView.tsx:759-762). The group header contradicts the row, and the ticket acceptance requires "not scanned".

## Advisory Notes
- The ~/.skilldeck/store folder is absent. The ticket log says the deletion was user-requested; I did not verify that request.
- Tooltips and the menu show the full launch line for MCP servers (server-side redaction is the only guard). Not a leak in what I checked.
- Pinned name column is an acknowledged follow-up, not a defect.

## Verdict: FAIL
Fix (minimal): in groupUnifiedRows case 'risk', use `key = r.kind === 'mcp' ? 'Not scanned' : r.riskGrade;`, add 'Not scanned' to the risk sort order and color map, and add a test that an MCP row lands in 'Not scanned', not 'clean'. Then re-run the Prove chain.
