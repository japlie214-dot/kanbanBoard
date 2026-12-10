---
id: C090
title: "T062 re-audit 2: PASS, A1 B5 B6 certified"
kind: qa
author: kb-qa
created_at: "2026-12-04T02:52:10Z"
updated_at: "2026-12-04T02:52:10Z"
tickets:
  - "memberberries/release/T062"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T062\": \"Pockets and Forms: declarative node forms, siloed pockets, generic remember with describe_form, granular kill switches (before 1.0.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T02:52:10Z)
## Verdict: PASS

Re-audit of memberberries/release/T062 (0.30.0) after C089. Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t062-qa-report-2.md

Fresh memb 0.30.0 release build (own target C:\tmp\qa62b), temp profiles, MEMB_* cleared, daemon and real data folder untouched.

### Process and checkpoint
- Ticket in verify, C089 note read. Execution-log duplicates (A1) and out-of-order B5 entry are cosmetic and remain (kanban_update only appends).
- Uncommitted evidence line in t062-a1-acceptance.md is text only; nothing committed or pushed.

### Diff review
- Re-run commits: 2f95c35 (evidence), 3ae9adc (pockets-acceptance.py), 45df457 (version). No source changes in the re-run. B1 to B4 source unchanged from C089.

### Testing ladder
- Positive: pocket-compat rehearsal vs 0.21.0, 0.22.0, 0.23.0: exit 0, PASS (Memory Pocket read and written, [pockets] refused, generated config read, custom-form node refused no echo, node unchanged).
- pocket_health: 8 passed, 0 failed, 1 ignored (needs MEMB_OLD_MEMB).
- uninstall tests: 5 passed. setup tests: 5 passed, 2 ignored (scheduled-task tests, not run).
- pockets-acceptance.py on 0.30.0: 84 of 84.
- smoke-packages.py: exit 0.
- cargo test --workspace: not re-run here; evidence 490 passed, 0 failed.

### Positive + Pluto witness
- Negative discriminator: rehearsal with the 0.30.0 binary as the older program fails (exit 1, "the store changed under a refused config"). Proves the rehearsal detects a non-refusing older program.

### Advisory notes
- Old programs are debug builds from C:\tmp\p7, as in the evidence. 0.26.0 to 0.28.0 not verified (0.29.0 stands in).
- Ignored scheduled-task tests not run to avoid touching the task scheduler.

### Certification
- A1: certified. B1 to B4: certified in C089, unchanged. B5 (uninstall, doctor, inspect): certified. B6 (compat and packages): certified.

Verdict: PASS
