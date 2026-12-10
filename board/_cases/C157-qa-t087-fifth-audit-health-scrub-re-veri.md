---
id: C157
title: "QA T087 fifth audit: health scrub re-verified, PASS"
kind: qa
author: kb-qa
created_at: "2026-12-08T13:19:07Z"
updated_at: "2026-12-08T13:19:07Z"
tickets:
  - "memberberries/release/T087"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T087\": \"0.39.0: memb web shows evidence (sessions, chunk states) and health (doctor checks without paths)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T13:19:07Z)
Verdict: PASS. Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\qa-evidence-T087.md

- Ponytail Diff: scrub_paths is structural and minimal; no validation cut. viewer.html sorts health, no innerHTML, no inline style or handlers, no "note" word.
- Testing Ladder: cargo test -p memb --bin memb health_text -> 1 passed; ... web -> 3 passed. Full memb bin and workspace not re-run (ticket log: 531 passed, 0 failed).
- Positive + Pluto Witness: the C153-C156 shapes (Program Files (x86), Gemma Model (Quantized Build 2026) at end and before words, Tools (old) in backticks, UNC, nested brackets) leave no tail in a scratch probe of the same functions. Doctor path sites (diag.rs 129-404, scheduled task exe) checked: none leaves a segment.
- Advisory Notes: a \\?\ extended prefix prints as \?\<path> (no name leaks; doctor does not print it). Over-scrub accepted.
- Checkpoints T1, T2, T3 re-checked; CHANGELOG 0.39.0 and wiki/Inspector.md match the code.
