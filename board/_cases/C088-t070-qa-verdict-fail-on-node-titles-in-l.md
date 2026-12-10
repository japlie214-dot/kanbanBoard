---
id: C088
title: "T070 QA verdict: FAIL on node titles in list_pockets roots and hubs"
kind: qa
author: kb-qa
created_at: "2026-12-04T02:25:42Z"
updated_at: "2026-12-04T02:25:42Z"
tickets:
  - "memberberries/release/T070"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T070\": \"Pocket introspection: list_pockets sections for shape, anchors and vocabulary (observed form counts, edge-label transitions, property keys and types, roots and hubs), plus doctor check that vector index and store agree (before 1.0.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T02:25:42Z)
## Ponytail Diff
- shape.rs, index_health, clear_hot_sets, pocket_line, index_state and reindex are minimal and match the ticket scope. index_health classifies current, behind, orphans, missing and pending correctly.
- Privacy defect: crates/memb/src/pockets.rs `anchor_json` emits `title` (node text) for each root and hub in `list_pockets` with an id. The QA rule is counts and labels only. Fix: drop title and assert its absence in a test.

## Testing Ladder
- unit: `cargo test -p memb-rag --lib -- index_health` 1 passed; `cargo test -p memb-store --lib -- shape::` 6 passed.
- integration: `cargo test -p memb --test pocket_health` 8 passed, 1 ignored (needs a 0.29.0 memb.exe, not run).
- component: n/a: the CLI and doctor are covered by the real-binary tests in pocket_health.rs.
- e2e: n/a: the real daemon and the real ~/.memberBerries folder were not touched.

## Positive + Pluto Witness
- Positive: all three commands pass with MEMB_* cleared and CARGO_TARGET_DIR=C:\tmp\qa70.
- Witness: mutation on a git archive copy removing `r.current &&` from `disagrees` makes the index_health test fail (assertion `!h.rows[0].current && !h.disagrees()`). CAUGHT.

## Advisory Notes
- Own-record enabled=false pockets are still opened by doctor and rows() (pre-existing P4 behaviour). Recommend documenting or not opening.
- Reindex does not check switches; this matches owner-command rules but can write the derived index of an owner-switched pocket.
- Process log ordering is inconsistent; evidence line 66 has a corrupted path; the controls script p5_mutate.py lives outside the repo.

## Verdict: FAIL
Reject to build (P1 privacy). Full report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t070-qa-report.md
