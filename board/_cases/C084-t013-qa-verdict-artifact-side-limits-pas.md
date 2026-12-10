---
id: C084
title: "T013 QA verdict: artifact-side limits (PASS with notes)"
kind: qa
author: kb-qa
created_at: "2026-12-03T09:07:39Z"
updated_at: "2026-12-03T09:07:39Z"
tickets:
  - "snowball/mcp/T013"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T013\": \"Verify artifact-side limits for the analysis app (synthetic data)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T09:07:39Z)
## Ponytail Diff
- Commit 1b5fa33 changes only mcp/claude-app.md (+22/-3). No sbcore or exe change in 2c40b9d..1b5fa33 (0 commits touch sbcore/). The uncommitted sbcore changes in the working tree predate T013.
- Doc change is minimal: replaces "design only" items with a measured table and an explicit untested list.

## Testing Ladder
- unit: n/a (documentation-only ticket, no code).
- integration: Prove python check exits 0. It is keyword-only (checks 'design only' absent, 'bridge' and 'isolation' present), so it proves little on its own.
- component: n/a.
- e2e: Live RESULT_SCAN('01c8d1c3-3204-129e-0000-70cdb3dd9d46') returned 9500 rows, ids 0..9499 (inside 24 h). Artifact read of https://claude.ai/artifact/JGHo2SXof25D3L8c1Z4PFK returns "artifact not found" (deletion confirmed).

## Positive + Pluto Witness
- Cross-check with QA-certified T006 table: payload sizes 156,221 / 245,823 / 270,188 / 270,189 match exactly; 2,414 truncated rows match; paging 5 pages (2000x4 + 1500) = 9500, contiguous ids. Consistent.
- Witness: db 300,000 bytes rejected vs 250,000 accepted (262,144-byte doc limit is consistent). Assets 20 MiB accepted vs 20 MiB+1 rejected.
- Witness: 140 s wait failed at 133.0 s (retryable false), 100 s passed at 108.2 s. Numbers match the Execution Log.
- Not overclaimed: isolation between viewers, retention across republish, and chart limits are explicitly NOT tested.

## Advisory Notes
1. Reply timeout: "about 125 s" is an inference, not a measurement. The measured bracket is 108.2 s passed and 133.0 s rejected. Relabel it as inferred, and base call-duration rules on the 108 s known-good bound. A 125 s design cap may be above the real limit.
2. Consequences paragraph: "page size at most 2,000 rows (224 K chars)" conflicts with the 130,000-char recommended margin in the Page step (about 1,160 rows at 112 bytes).
3. Page step says the artifact bridge limit is "unmeasured", which conflicts with the new table row (bridge passes full responses up to 270,189 chars).
4. The 500-row payload (55,833 chars) and the 4.3 to 9.1 s call timings are in the doc but not in the Execution Log.
5. The relay note (hidden-tab wait_for 75 s) is in the doc but not in the Execution Log.
6. The Prove check is keyword-only and would pass with missing measurements. Consider a stronger check.

Verdict: PASS (approve with notes). None of the items above is a P0/P1 gate failure; the measurements are internally consistent and the untested areas are stated.
