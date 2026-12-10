---
id: C082
title: "T006 re-audit after C081: verdict FAIL (P1)"
kind: qa
author: kb-qa
created_at: "2026-12-03T08:42:11Z"
updated_at: "2026-12-03T08:42:11Z"
tickets:
  - "snowball/mcp/T006"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T006\": \"Investigate Claude analysis app and Artifact Relay\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T08:42:11Z)
## Ponytail Diff
- Fix commit 2c40b9d touches only `mcp/claude-app.md` (4 insertions, 2 deletions). No code changed.
- Acceptance node 2 is now scoped to the verified run/page/commit workflow. Persist, Profile and chart, and artifact-side steps are labelled design-only in the doc, which meets C081's first fix option.
- The client-cap line (item 5) now says Claude Code refused the 156,221-character response and that the threshold lies below it. The table matches the saved evidence files: 156,221 / 245,823 / 270,188 / 270,189 bytes, all under `tool-results` with the `mcp-2fc13e6c...-sql_exec_tool-...` prefix. The `sql_exec_tool-17962869*` glob in the request matches nothing, but the four files exist with that timestamp. P2 is resolved.

## Testing Ladder
- Prove (`python -c` check on `mcp/claude-app.md`): PASS, exit 0.
- unit / integration / component / e2e: n/a: documentation-only change, no code or runtime seam touched.

## Positive + Pluto Witness
- Positive: the doc's verified-limits table and the Run/Page/Commit steps agree with the evidence file sizes.
- Witness (cross-reference): the doc states "Persist, Profile and chart ... tracked in follow-up ticket T013". Checked `snowball/mcp/T013` on the board. It exists but is still the unfilled template:
  - Outcome: placeholder text.
  - Scope: `src/...` placeholder.
  - Prove: `pytest tests/test_feature.py -v` placeholder.
  - Plan: covers bridge limits, assets/db persistence, viewer isolation and deletion. It has no Profile or chart step.
  - Acceptance node 4 exists, but with no scope or runnable Prove it cannot be certified.
- The doc therefore points to a follow-up that does not yet hold the Profile/chart work it is cited for, and that has no scope or runnable Prove. This is the "unmet acceptance / scope" class and is P1.

## Advisory Notes
- The T006 Prove only checks for four keywords. It does not test the claims. Acceptable for a research ticket, but weak.
- The doc's "Open before build" list omits profile/chart if T013 is the home for them.

## Verdict: FAIL
Reject P1 -> build. Minimal fix, either:
1. Fill T013 with a real Outcome, Scope (the doc and `mcp/claude-app.md` only), a runnable Prove, and a Profile/chart step with its own acceptance. Then re-point the doc to it; or
2. Remove the "tracked in T013" pointer for Profile/chart and state they are unscheduled design-only.
