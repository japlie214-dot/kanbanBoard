---
id: C165
title: "QA PASS: v552 passkey sync on resume"
kind: qa
author: kb-qa
created_at: "2026-12-10T01:17:06Z"
updated_at: "2026-12-10T01:17:06Z"
tickets:
  - "kanban-system/v552-passkey-sync-on-resume/T001"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v552-passkey-sync-on-resume"
ticket_titles_json: "{\"kanban-system/v552-passkey-sync-on-resume/T001\": \"Run passkey sync on every SessionStart source (resume included); release 5.5.2\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T01:17:06Z)
## Ponytail Diff
- hooks/hooks.json: the kb_qa_otp.py --sync command is in its own SessionStart group with no matcher. Identity hooks keep startup|compact. The sync script ignores the SessionStart source, so resume is covered.
- Version 5.5.1 to 5.5.2 in all manifests, mcp_server.py, viewer.py, shell.js. dist verified at 5.5.2 with the matcher-less sync group.

## Testing Ladder
- unit: n/a (config and version change; covered by test_session_start_runs_passkey_sync)
- integration: python -m pytest tests -q -> 146 passed
- component: n/a: hook config only, no UI component changed
- e2e: claude plugin validate . -> passed with warnings (LICENSE only, outside this ticket)

## Positive + Pluto Witness
- Positive: parsed SessionStart sync group has no matcher; exactly one sync group.
- Witness: the test fails if a matcher is re-added to the sync group.
- Caveat: static config check only; no live resumed session run.

## Advisory Notes
- Add an unmocked smoke run of `python -S kb_qa_otp.py --sync` in a later ticket.
- Tag v5.5.2 not verified (expected per ticket).

Verdict: PASS
