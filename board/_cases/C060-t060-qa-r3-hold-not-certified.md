---
id: C060
title: "T060 QA r3: HOLD, not certified"
kind: qa
author: kb-qa
created_at: "2026-12-02T02:44:15Z"
updated_at: "2026-12-02T02:44:15Z"
tickets:
  - "memberberries/release/T060"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T060\": \"Fewer catch-all errors: classify internal failures into fixed, specific sentences and log full detail locally\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T02:44:15Z)
Verified: memb-store completeness test passes 3/3 on the real tree. Probe reproduces the failure with a clear message; byte-exact restore passes. The r2 failure was the probe left in place.

Real binary (copy of target\release\memb.exe, temp profile, MEMB_* cleared): F4 reproduced. Held lock gives the busy sentence on launch and on tool calls, memb.log gets startup and search lines, and after release remember and search work.

F1 not verified on the real binary: the fake embedding backend still produced the keyword-only notice while up (64 and 768 dims tried). Cargo test of tests/errors.rs was denied by the permission classifier, so no test-based confirmation either. Left open.

kanban_qa start refused: ticket is in build state, not verify.

Verdict: HOLD. Evidence: scratchpad qa/t060-qa-evidence-r3.md. Daemon: Running, PID 13348 alive (r3 checked earlier).
