---
id: C064
title: "T064 QA verdict: note to node rename, 0.24.0"
kind: qa
author: kb-qa
created_at: "2026-12-02T05:32:34Z"
updated_at: "2026-12-02T05:32:34Z"
tickets:
  - "memberberries/release/T064"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T064\": \"Rename note to node in code, tool text, replies, docs and mirrors (user decision: no 'note', use 'node'); old input and stores keep working\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T05:32:34Z)
**Verdict: PASS** (no P0/P1 found).

- **Ponytail Diff:** mechanical rename; persisted keys (note_id, related_note_ids, v1 notes key, notes_v2 table, note:{}:{} hash input, curator action names) unchanged, with serde aliases. Advisory: the scan allow-list matches by substring on the whole line, so a new user-visible sentence sharing an allowed substring would pass.
- **Testing Ladder:** cargo test --workspace --locked --offline --no-fail-fast exit 0, 303 passed, 0 failed (my target dir). node-compat-rehearsal.py with a real 0.23.0 binary (memb 0.23.0): PASS both directions. Release build, package.py and smoke-packages.py were orchestrator-reported and not re-run by me.
- **Positive + Pluto Witness:** real `memb mcp` over stdio in a temp profile. tools/list and server instructions contain no note word; remember, search, inspect, update, retract reply with node/nodes/affected_nodes; not-found returns node null; supersede-on-fact refusal, fact-without-parents refusal, and bad-argument sentences name the rule with no note; unconfirmed mutation is gated.
- **Advisory Notes:** substring allow-list (above); claim supersede, CLI config max_nodes and curator ledger on disk not probed by me; host-side verification still open.

Evidence: scratchpad qa-T064-evidence.md (absolute path given to approve).
