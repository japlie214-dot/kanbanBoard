---
id: C141
title: "QA verdict T083: trial-ready curator (0.36.0)"
kind: qa
author: kb-qa
created_at: "2026-12-08T06:22:44Z"
updated_at: "2026-12-08T06:22:44Z"
tickets:
  - "memberberries/release/T083"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T083\": \"Trial-ready curator: report, run id and run rollback, longer logs (0.36.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T06:22:44Z)
## Verdict: PASS (approve with notes)

Evidence file: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\qa-T083-evidence.md

**Ponytail Diff:** 14 files, 463+/44-. No change to crates/memb-curator/src/agentic.rs, the store crates or the host tool list. curator_mcp.rs only switches add_after to add_run with the run id.

**Testing Ladder:**
- fmt --check: exit 0
- clippy -D warnings: exit 0
- curator_server: 6 passed, 0 failed, 1 ignored
- memb bin: 103 passed, 0 failed
- memb-curator: 39 passed, 0 failed
- Workspace test not re-run (cited from w036 log: 524 passed, 0 failed)

**Checkpoints:**
- A1: ledger run field, old records load, key omitted when absent; text pass tags t<time>; agent tags via add_run; run_id 1..64 of [A-Za-z0-9_-]. Pass.
- A2: prune_logs by prefix, age (30 d, MEMB_LOG_KEEP_DAYS 1..3650) and cap (5000); rotated names agent-calls.jsonl.<epoch ms>; defer_reasons in agentic object. Pass.
- A3: curate report reads logs and ledger only; keys match the fields curate.rs writes; SECRET TITLE test passes. Pass.
- T1: a_run_tags_its_proposals_lists_them_and_can_be_rolled_back_as_one passes. Pass.
- T2: wrong confirmation, unknown or malformed run, MEMB_INTERNAL refusal, old-record load, prune untouched files. Pass.
- T3: CHANGELOG and wiki numbers match code. Pass.

**Positive + Pluto Witness:** rollback --run requires exact `ROLLBACK RUN <run>`, acts only on status applied with revisions and that run, newest first, stops with the proposal id on failure. MEMB_INTERNAL refused in main.rs.

**Advisory Notes:**
- P2-1: rollback does not check `after` dependants from a later run; not documented as a limit. Add one sentence to CHANGELOG and wiki.
- P2-2: prune_logs uses an empty prefix for the two dedicated log folders, so it prunes all their files. Harmless; not the prefix rule.
- P2-3: rollback --run with only revision-less records asks for confirmation then reports 0 undone. Say so in the preview.
