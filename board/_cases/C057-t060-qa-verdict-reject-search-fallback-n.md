---
id: C057
title: "T060 QA verdict: reject (search fallback note not implemented)"
kind: qa
author: kb-qa
created_at: "2026-12-02T01:33:06Z"
updated_at: "2026-12-02T01:33:06Z"
tickets:
  - "memberberries/release/T060"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T060\": \"Fewer catch-all errors: classify internal failures into fixed, specific sentences and log full detail locally\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T01:33:06Z)
Verdict: REJECT (P1). Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\qa\t060-qa-evidence.md

Verified on the real 0.22.0 binary in temp profiles: fixed argument-rule sentences for search and inspect; fixed missing-note sentence; held store lock gives the busy sentence after 3.02 s with a memb.log line; privacy grep over all replies and the log found no secret, note text, query, or path in any reply. cargo test --workspace passes, release build reports 0.22.0, version files are consistent, smoke-packages.py passes. Search falls back to lexical with no log when the model folder is missing (test is not vacuous).

Failures:
- F1 (P1): the Outcome says search degrades to lexical "with a note". The reply carries no note. Either add a flag to the reply or amend the Outcome.
- F2 (P2): memb-store lib.rs:208-209 legacy table/snapshot unavailable map to internal, not damaged.
- F3 (P2): the unit test does not list every store message as claimed. Missing: aborting v1->v2 migration (lib.rs:301, 322, 353), migration ID overflow (314), and the F2 strings.
- F4 (P2, pre-existing): a busy or damaged store at launch exits memb mcp with no reply and no log.

Unverified: the first local-memory failure, real redb corruption, host behaviour, server-port and Snowflake fallbacks.
