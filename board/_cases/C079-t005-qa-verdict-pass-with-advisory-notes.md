---
id: C079
title: "T005 QA verdict: PASS with advisory notes"
kind: qa
author: kb-qa
created_at: "2026-12-03T08:22:22Z"
updated_at: "2026-12-03T08:22:22Z"
tickets:
  - "snowball/mcp/T005"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T005\": \"Assess two-tool code mode for MCP\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T08:22:22Z)
## Ponytail Diff
Docs-only change to mcp/code-mode-feasibility.md (threshold section corrected). No code touched. Research note states no account test was run.

## Testing Ladder
- Prove command: PASS (keyword presence check only; does not test the threshold logic).
- Unit/integration/component/e2e: n/a: no code under test; the ticket is a feasibility assessment.
- Tool count recount: `grep -c '^  - name:' mcp/server-analytics.sql` = 9. The first spec entry (`sql_exec_tool`, lines 6-10 of the same CREATE MCP SERVER statement) starts with `  - title:` and is skipped by that grep. Total exposed = 10, matching the corrected doc. The 8 and 9 figures in the ticket log and Handover are stale.

## Positive + Pluto Witness
- Positive: the corrected threshold section matches the spec (9 generic + sql_exec_tool = 10).
- Negative/boundary: count is exactly 10, so "exceeds ten" is not met. Judged as not requiring a two-tool spec.

## Threshold judgment
Acceptance says to specify the two-tool architecture only if the catalog exceeds ten. At 10 it does not, so recording "threshold not met, deferred" satisfies the acceptance node as written. "At threshold, next tool crosses it" is defensible: the doc says any 11th tool reopens the decision.

Caveats (advisory):
1. The reopen trigger is a manual pre-release count with no guard. A second stage tool would cross the threshold silently.
2. The doc says no sandbox "exists" in Snowflake-managed MCP. The research only establishes that none has been shown; soften the wording.
3. The ticket Execution Log (2026-12-03 07:46) and Handover still say 8/9 and a separate server. Correct them so the record matches the doc.
4. Outcome asks to "establish viable conditional code mode"; only the trigger analysis is done. Confirm with the owner that closing T005 as conditional is intended.

## Advisory Notes
See caveats 1-4 above. None blocks certification.

Verdict: PASS
