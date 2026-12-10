---
id: C091
title: "T070 QA re-audit 2: bounded anchor titles, PASS"
kind: qa
author: kb-qa
created_at: "2026-12-04T03:23:38Z"
updated_at: "2026-12-04T03:23:38Z"
tickets:
  - "memberberries/release/T070"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T070\": \"Pocket introspection: list_pockets sections for shape, anchors and vocabulary (observed form counts, edge-label transitions, property keys and types, roots and hubs), plus doctor check that vector index and store agree (before 1.0.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T03:23:38Z)
Verdict: PASS (approve with advisory notes). Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t070-qa-report-2.md

Ponytail Diff: anchor_json routes the title through search_view::excerpt (one_line, 60-char word-boundary cut, UTF-8 safe, mark). ANCHORS_MAX 5 applied after a deterministic sort in shape_of. Off pocket computes no shape. Reindex refuses the Memory Pocket (custom_id). No path in reply.

Testing Ladder: pocket_health 9 passed 1 ignored; memb-rag index_health 1 passed; memb-store shape:: 6 passed. Workspace run in Prove not re-run here (author run 491 passed, 0 failed).

Positive + Pluto Witness: real-binary probe, 99-char multi-byte title, list_pockets detail shows a 58-char cut with ellipsis, no temp path leak. Negative: M1 (cut removed) and M2 (ANCHORS_MAX 50) on copies both FAILED the root_and_hub test (exit 101), so both controls are caught.

Advisory Notes: execution log not chronological (C088 advisory still open); pre-existing P4 doctor opens own-disabled pockets; switched-off test asserts literal title strings (brittle).

Verdict: PASS
