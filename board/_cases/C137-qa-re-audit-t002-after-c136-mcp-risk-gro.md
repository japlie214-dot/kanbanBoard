---
id: C137
title: "QA re-audit T002 after C136: MCP risk grouping"
kind: qa
author: kb-qa
created_at: "2026-12-08T04:55:01Z"
updated_at: "2026-12-08T04:55:13Z"
tickets:
  - "skilldeck/capability-view/T002"
projects:
  - "skilldeck"
epics:
  - "skilldeck/capability-view"
ticket_titles_json: "{\\\"skilldeck/capability-view/T002\\\": \\\"Restore the full inventory app and evolve it: agent columns, MCP rows, grouping, menu, sticky header\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T04:55:01Z)
## Ponytail Diff
- `web/src/api/grouping.ts:723` `groupUnifiedRows` risk mode: `key = r.kind === 'mcp' ? 'not scanned' : r.riskGrade`. MCP rows no longer file under 'clean'.
- Ordering `order` map (line ~750) adds `'not scanned': 5`, after `clean: 4`. Correct.
- Neutral color: `RISK_HEX['not scanned'] = '#94a3b8'` (slate), used via `colorForBucket` for risk mode. Correct.
- Minimal change, no validation removed. No scope drift beyond the C136 fix.

## Testing Ladder
- unit: `node --test web/tests/grouping.test.ts web/tests/capabilities.test.ts` -> 11 pass, 0 fail (includes new test `grouping by risk files MCP servers under "not scanned", never under a grade`).
- typecheck: `npm --prefix web run typecheck` -> clean.
- build: `npm --prefix web run build` -> built, exit 0.
- integration: `cargo test --workspace` -> 5+12+9+8+31 = 65 pass, 0 fail.
- component: n/a: no component test runner in the Prove chain; risk cell verified by code read.
- e2e: n/a: release/CDP screenshots not in this re-audit scope (daemon not touched).

## Positive + Pluto Witness
- Positive: `buckets.map(label)` equals `['clean', 'not scanned']`; `buckets[1].rows` all `kind === 'mcp'`.
- Negative: `buckets[0].rows` (clean) contains no `kind === 'mcp'` row.
- MatrixView (`web/src/views/MatrixView.tsx:751-767`): MCP risk cell renders the 'not scanned' span, not a StatusPill; no grade pill shown for MCP.
- Counts (`MatrixView.tsx:77-85`): no 'clean' count exists. MCP rows have riskGrade 'clean' so they are excluded from `risks` (line 83) and from the Risks filter (line 130). They are counted only in `mcp`. Nothing presents MCP as scanned or clean. Acceptable.
- SecurityView uses `normalizeWorkbenchRows` only (no MCP rows), so no MCP row shows a grade there.

## Advisory Notes
- The Risks chip silently excludes MCP rows rather than showing them as unknown. Correct, not a defect. Optional: a tooltip stating MCP servers are not scanned.
- Store deletion (~/.skilldeck/store) is user-authorized per the ticket; not re-audited.
- Regression check against 33650a5: the change is confined to the risk key and bucket ordering. No regression found.

## Verdict: PASS

## Reply (kb-qa · 2026-12-08T04:55:13Z)
## VerifyT002 checkpoint (acceptance)
- Verified in this audit: typecheck clean; node tests 11/11; web build exit 0; cargo test --workspace 65 pass / 0 fail.
- Not re-run in this audit, by scope: release build (user said skip) and CDP screenshots / daemon restart (user said do not touch daemon on 3847). Prior run's evidence is in the ticket Execution Log; it is not re-verified here.
- Result: VerifyT002 partially verified. Certification of the C136 fix is PASS; the release/screenshot acceptance items remain unverified in this session.
