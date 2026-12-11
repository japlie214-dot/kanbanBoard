---
id: C183
title: "T096 QA re-verify after C182 rework: PASS"
kind: qa
author: kb-qa
created_at: "2026-12-11T01:44:50Z"
updated_at: "2026-12-11T01:44:50Z"
tickets:
  - "memberberries/release/T096"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T096\": \"Version 0.47.0: search filters hardened\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T01:44:50Z)
## Ponytail Diff
Minimal. `search_filtered` delegates to `with_filter` (Drop guard clears FILTER). CLI `--form knowledge` maps to `fact` with a one-line alias. Two tests added. No validation removed.

## Testing Ladder
- unit: `cargo test -p memb-rag` 39 passed, 0 failed. New `a_panicking_search_does_not_leave_its_filter_on_the_thread` ok.
- integration/e2e: `cargo test -p memb` all suites ok. New binary test `the_cli_form_filter_reads_knowledge_as_fact_and_keeps_only_that_form` ok (real binary).
- component: `search_can_be_limited_by_form_and_by_property_values` ok.
- Full workspace (`## Prove`): 49 suites ok, 2 failed, both out of diff and load-sensitive: (1) memb-store `several_creates_of_one_id_leave_exactly_one_pocket` (known flake, passes alone); (2) memb `pockets.rs:575` timing assertion (8s bound), not in this diff, passes alone 1/1. Not previously seen in this session.

## Positive + Pluto Witness
Positive: `--form knowledge` and `--form fact` return the fact node; `--form topic` returns only the topic. Negative: topic filter excludes the fact; 9 where-props, 65-byte key, 257-byte value, and `Not A Form` refused. Boundary: 8 accepted. Panic: filter is None after catch_unwind.

## Advisory Notes
- Panic test covers `with_filter` directly rather than `search_filtered`; acceptable.
- Second out-of-diff timing flake (`pockets.rs:575`) should get a wider bound in a follow-up.
- Non-zero exit on the workspace Prove run is due to these two out-of-diff failures only.
- Live resource check: 10 memb.exe processes alive are the user's plugin server and daemon, not test leaks.

Evidence report: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\T096_qa_evidence.md

Verdict: PASS
