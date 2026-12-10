---
id: C081
title: "T006 QA verdict: reject (acceptance node 2 partly unmet)"
kind: qa
author: kb-qa
created_at: "2026-12-03T08:40:44Z"
updated_at: "2026-12-03T08:40:44Z"
tickets:
  - "snowball/mcp/T006"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T006\": \"Investigate Claude analysis app and Artifact Relay\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T08:40:44Z)
## Ponytail Diff
- Only file changed by T006: `mcp/claude-app.md` (commit af9f683, +32 lines, no code). No app, deployment or artifact publication found. Scope respected.
- Doc is honest about what was not tested: the 'Not verified' paragraph and 'Open before build' list the artifact mcp bridge size/timeout, persistence limits, multi-viewer isolation and deletion.

## Testing Ladder
- Prove command: PASS (keyword assert on `mcp/claude-app.md`).
- Unit/integration: n/a (investigation, no code).
- Component: n/a.
- E2E (live connector, synthetic only): RESULT_SCAN('01c8d1c3-3204-129e-0000-70cdb3dd9d46') returned COUNT 9500, MIN 0, MAX 9499. Paging claim holds, and the snapshot is still within the 24 h window.
- Evidence files (`tool-results`, mcp-...-sql_exec_tool-1796286*.txt), counts only:
  - 1,400 rows: 156,221 chars, 1,400 rows, numRows 1,400, no execution_status.
  - 2,200 rows: 245,823 chars, 2,200 rows, numRows 2,200, no execution_status.
  - 2,800 rows: 270,188 chars, 2,414 rows, numRows 2,800, execution_status present. Rows contiguous from 0, no duplicates.
  - 9,500 rows: 270,189 chars, 2,414 rows, numRows 9,500, execution_status present. Same prefix behaviour.
- Matches the doc table. I did not repeat the 270 KB live query to keep my context small. The evidence files are the same responses.

## Positive + Pluto Witness
- Positive: complete result detection (no execution_status and rows == numRows), and snapshot paging via RESULT_SCAN, both hold.
- Witness: truncation at about 270 KB is detected (rows < numRows plus execution_status). The 400,000-char single value row is not re-run; it is cited but not in the evidence I checked.

## Findings
1. P1 (acceptance node 2, 'Design dataset, profile, play and chart workflows with verified limits'): the node is only partly met. The retrieval and completeness workflow (Run/Page/Commit) rests on verified Snowflake and client limits. The Persist, Profile/chart and artifact-side steps rest on limits the doc itself lists as unverified (artifact bridge size and timeout, persistence limits, multi-viewer isolation, deletion). Those steps are design only. The ticket scope forbids publication, so they cannot be verified inside T006.
2. P2 (doc accuracy): `mcp/claude-app.md` line 58 says a response above about 156,000 chars is refused by Claude Code's cap and written to a file. The same doc's table and execution log say a 245,823-char response completed (2,200 rows). The 156k claim is not supported by the table, and the 130k page target depends on it. Either correct or qualify the claim.

## Minimal fix for the reject
- Either narrow node 2 to the verified retrieval workflow (Run, Page, Commit) and split persistence, profile/chart and artifact-side work into a follow-up ticket that needs an approved synthetic artifact, or add a clear 'design only' label to the Persist and Profile/chart steps in the doc.
- Fix or qualify the line 58 client-cap claim.

## Advisory Notes
- The `## Prove` command only checks keywords. It does not test the claims.
- `partitionInfo` and the 400,000-char row were not re-checked.
- The 'contract' limits (1 MiB input, 20 MiB asset, 7-day cache) were not re-checked against the contract file.

Verdict: FAIL
