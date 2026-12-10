---
id: C037
title: "T050 QA: Antigravity MCP entry works as shipped"
kind: qa
author: kb-qa
created_at: "2026-12-01T02:44:43Z"
updated_at: "2026-12-01T02:44:43Z"
tickets:
  - "memberberries/release/T050"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T050\": \"Antigravity package: verify the MCP server starts and a model-driven turn calls a memb tool\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T02:44:43Z)
## Ponytail Diff
Two files, docs only: `evidence/t013-hosts.md` (new section, T050) and `wiki/Hooks.md` (one sentence). No code, no version or CHANGELOG change. `packages/agy/mcp_config.json` unchanged.

## Testing Ladder
- unit: n/a, no code changed.
- integration: `python scripts/smoke-packages.py` exit 0 (hooks for memb.plugin, memb-agy.zip, memb-codex.zip; `agy plugin validate --strict` ok; cross-process shared-memory PASS).
- component: n/a, no UI change.
- e2e: not re-run by QA (model quota errors are intermittent). The transcript and log were checked for consistency against the ticket log and the isolated-store mtimes.

## Positive + Pluto Witness
- Positive: after install, agy recreated the MCP folder with 10 tool schemas, and a `-p` turn called `memb_memb/search` and answered with the seeded note.
- Negative: after plugin uninstall the folder is not recreated. Without an allow rule, headless agy auto-denies the MCP call (disclosed, three attempts).
- Isolation: default store `%LOCALAPPDATA%\memberBerries\memory.redb` mtime is 12/1/2026 9:23:06 AM, unchanged by this audit. Isolated `C:\tmp\t050\data` was written at 09:42.

## Advisory Notes
- Duplicate `[SKIP] M2` lines in the ticket Execution Log (cosmetic).
- One successful live run, one agy version (1.5.20), one model. Cowork still out of scope.

## Verdict: PASS
