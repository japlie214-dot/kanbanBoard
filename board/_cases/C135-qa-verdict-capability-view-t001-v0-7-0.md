---
id: C135
title: "QA verdict: capability-view T001 (v0.7.0)"
kind: qa
author: kb-qa
created_at: "2026-12-08T04:22:12Z"
updated_at: "2026-12-08T04:22:12Z"
tickets:
  - "skilldeck/capability-view/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/capability-view"
ticket_titles_json: "{\"skilldeck/capability-view/T001\": \"Capability table: skills + MCP servers by agent, details drawer, Vet & install side page\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T04:22:12Z)
## Ponytail Diff
- `web/src/api/capabilities.ts` is a pure model. Skill copies map to agents through `folderReaders` (harnesses of the target plus `also_reads_targets`). Plugin and MCP entries map through `agentIdOf`. Agents appear as columns only when they are detected through their own single-reader folder, a plugin, or an MCP registration (`detectedAgents`). A shared `~/.agents/skills` therefore does not invent columns. Cells for undetected agents are dropped (`buildCapabilities`).
- Removed components have no remaining references (grep for MatrixView, McpView, SkillActionMenu, ColumnHeaderHelp, BudgetBar, section-inventory, section-mcp returns nothing under web/src and web/tests).
- Minor scope drift: `AppShell.getStoredScheme` default changed from `'dark'` to `'dark light'`. It is not in the ticket Scope. Advisory only.

## Testing Ladder
- unit: `node --test web/tests/grouping.test.ts web/tests/capabilities.test.ts` = 9 pass, 0 fail (3 grouping, 6 capabilities, including negatives: undetected agent hidden, disabled copy is off, differing MCP launch is differs, skill and MCP with one name stay separate).
- typecheck and vite build: pass.
- integration: `cargo test --workspace` = all suites ok (31 in skilldeck_core, 5, 12, 9, 8 and the others, 0 failed).
- component: n/a: no component test harness in the Prove chain; the view was not rendered here.
- e2e: n/a: the live daemon was not exercised in this QA pass. Ticket execution log cites headless screenshots; not re-verified.

## Positive + Pluto Witness
- Positive: the Prove chain exits 0.
- Witness (negative): capabilities.test.ts covers undetected agents, disabled plugin copy (off), and differing MCP launch (differs). These pass.
- Accessibility: row name is a `<button>` with an aria-label that includes status, so rows are keyboard reachable. Escape clears the selection (window keydown). Kind toggles use aria-pressed. The status line is aria-live. The drawer is an `<aside>` with aria-label and a close button.

## Advisory Notes
- The details drawer does not move focus to itself on open and does not restore focus on close. Consider focus management.
- The `getStoredScheme` default change is unexplained in the ticket.
- The Vet page keeps SecurityView, QuarantineView and the MarketplacesPanel. The Inspector "Open files" path still goes through `openSkillInspector`.

Verdict: PASS
