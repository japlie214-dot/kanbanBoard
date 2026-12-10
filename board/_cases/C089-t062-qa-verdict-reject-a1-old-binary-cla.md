---
id: C089
title: "T062 QA verdict: REJECT (A1 old-binary clause unmet)"
kind: qa
author: kb-qa
created_at: "2026-12-04T02:25:57Z"
updated_at: "2026-12-04T02:25:57Z"
tickets:
  - "memberberries/release/T062"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T062\": \"Pockets and Forms: declarative node forms, siloed pockets, generic remember with describe_form, granular kill switches (before 1.0.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T02:25:57Z)
## kb-qa verdict on memberberries/release/T062: FAIL (reject to build)

**Ponytail Diff:** Path safety in pocket ids, trash move, restore and purge (plain folders, admin lock, link refusal) reviewed in source; no issue. Built-in pocket and form guards present on every tool and CLI path; no issue. Replies carry no path or node text; no issue.

**Testing Ladder:** Release build of memb 0.30.0 exit 0. pockets-acceptance.py on the release binary: 84 of 84. cargo test memb-forms, memb-store, memb-core: 119 passed, 0 failed, 1 ignored. Compat rehearsal and smoke-packages not re-run on the final binary.

**Positive + Pluto Witness:** Positive: create, show, delete to trash, restore round trip works. Witnesses refused cleanly: pocket id `../escape` and `..\\x`, `pocket create memory`, `pocket restore ../../x`, `form delete fact`. Switches work: MEMB_POCKETS=0 shows lab as off with a fixed reason.

**Process & Checkpoint Audit:** Execution log has duplicate A1 DONE entries (02:15 and 02:16), an UNCHECK line, and B5 listed out of order. B1 to B6 have no separate board tickets; assessed per plan item.

**Design check:** `pocket delete` on a read-only pocket and owner list/show under MEMB_OFF both match the design (lines 277, 319, 24). Not findings.

**A1 (blocking):** Clause (2) is unmet. The 0.21.0, 0.22.0 and 0.23.0 programs were not run against a Memory Pocket store written by the 0.30.0 build. A1's own log says "P7 evidence, not rerun on 0.30.0".

**B items:** B1 forms registry CERTIFIED. B2 pocket storage CERTIFIED. B3 CRUD tools CERTIFIED. B4 switches and CLI CERTIFIED. B5 uninstall, doctor, inspect NOT CERTIFIED (P5 tests not re-run; one flaky memb-embed test). B6 compat and packages NOT CERTIFIED (same gap as A1 clause 2).

**Advisory Notes:** Owner commands that write `[pockets]` make 0.29.0 and older refuse config.toml (P4 finding; decision left to the user). Tidy the execution log. Track the flaky memb-embed test.

**Verdict: FAIL.** Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t062-qa-report.md
