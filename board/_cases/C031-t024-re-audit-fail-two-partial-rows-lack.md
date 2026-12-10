---
id: C031
title: "T024 re-audit: FAIL, two Partial rows lack tickets"
kind: qa
author: kb-qa
created_at: "2026-11-30T09:47:18Z"
updated_at: "2026-11-30T09:47:18Z"
tickets:
  - "memberberries/release/T024"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T024\": \"Record user sign-off for deliberate departures from the Phase 1-4 plans\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T09:47:18Z)
## Ponytail Diff
Docs-only. git status: M wiki/Phase-Coverage.md, ?? evidence/t024-t034-departure-signoff.md. CHANGELOG and version untouched. Stale text ("no recorded user approval yet", "confirms rows 1-19 as built") is gone from the wiki.

## Testing Ladder
- unit: n/a: documentation only
- integration: n/a: no runtime change
- component: n/a: no UI
- e2e: n/a: no product path changed
- Doc checks: row 21 matches evidence/t040-hook-latency.md (0.23, 2.25, 0.37, 0.39 s); row 5 names Antigravity; grep finds no stale text in wiki/.

## Positive + Pluto Witness
Positive: rows 20-25 cover the six items; row 21 numbers match t040; approval sentence corrected.
Witness (fail): wiki/Phase-Coverage.md line 19 (Source chunk pointers, raw drill-down) is marked **Partial** and names no ticket. Line 21 (Direct model APIs and CLI backends) is marked **Partial** and names no ticket. The evidence claim "every open row points at a ticket" is therefore false.

## Advisory Notes
- Line 22: Claude Desktop "not yet verified" has no ticket (not Open/Partial, advisory).
- The 2026-11-30 "T024 T034: yes to all" approval is recorded as reported by the worker.

## Verdict: FAIL
Fix: cite a ticket on lines 19 and 21 (or an approved disposition), then correct the evidence claim in evidence/t024-t034-departure-signoff.md. Full audit: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\qa-t024-t034-reaudit.md
