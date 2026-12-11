---
id: C196
title: "QA round on T008: QA.md notebook verdict FAIL (F1-F5)"
kind: qa
author: kb-qa
created_at: "2026-12-11T04:21:02Z"
updated_at: "2026-12-11T04:21:02Z"
tickets:
  - "kanban-system/v560-kb-qa-review-loop/T008"
projects:
  - "kanban-system"
epics:
  - "kanban-system/v560-kb-qa-review-loop"
ticket_titles_json: "{\"kanban-system/v560-kb-qa-review-loop/T008\": \"Board-level QA.md injected into every kb-qa audit\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T04:21:02Z)
Verdict: FAIL -> build. Evidence: evidence/kanban-system/v560-kb-qa-review-loop/T008-qa.md

Ponytail Diff: kb_qa_rules.py edit/create run read-check-write-log without board_lock (F1). Actor and ticket are free text; actor "kb-qa" is accepted from work mode (F2). Start qa_rules payload is capped by entry count only (F3). Approve checks the hash at approve time, not the start hash (F4). F5 (P2): unlocked log append, silent skip of bad lines.

Testing Ladder: unit tests/test_v560_qa_rules.py 11 passed; full suite 233 passed, 1 skipped. Unmocked temp-board probes: forged actor kb-qa accepted; 40 concurrent edits left 2 notes on disk with 40 log entries; start payload 2.41 MB.

Positive + Pluto Witness: absent/create/edit/refusal/guard/viewer paths behave as tested. Witnesses for F1 to F3 fail as described in the evidence.

Advisory Notes: Q5 and Q6 remain with the user. The server instruction is advisory; only the hash citation is enforced.

Verdict: FAIL
