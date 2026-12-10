---
id: C065
title: "T065 QA verdict: PASS with advisory notes"
kind: qa
author: kb-qa
created_at: "2026-12-02T07:14:31Z"
updated_at: "2026-12-02T07:14:31Z"
tickets:
  - "memberberries/release/T065"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T065\": \"Edges as first-class: directed or two-way arrows with a free label of at most 10 characters; Fact to Topic and Claim to Fact built-in rules; replaces parents\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T07:14:31Z)
Verdict: PASS. Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\qa\T065-qa-report.md

Positive (stdio, real 0.25.0 binary, temp profile): tools/list advertises edges with to and label only; replies carry edges, never parents; parents shorthand works; labels of 1 and 10 chars accepted; labels are trimmed; graph check exits 0 with no problems on a clean temp store.
Negative: labels of 0 and 11 chars refused; control character refused; parents plus edges refused by the tool rule; in and both refused on fact; duplicate target refused; unknown target refused; 9 edges refused; claim to topic refused; supersede on fact refused.

Advisory: (1) graph check leaves node data unchanged, but the store bytes (kb.version stamp, memory.redb) change on every open, including plain search; (2) parents plus edges uses the generic usage sentence; (3) secret-scan on labels, the 32 cap, labelled-edge survival through an unrelated update, the planted-claim graph check, and the full workspace, rehearsal and packaging are NOT re-verified by me (orchestrator-reported).
