---
id: C010
title: "T032 QA: injection cap and score floor"
kind: qa
author: kb-qa
created_at: "2026-11-27T06:12:19Z"
updated_at: "2026-11-27T06:12:19Z"
tickets:
  - "memberberries/release/T032"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T032\": \"Retrieval injection budget and score floor (Phase 4 config: 750 tokens, 0.42)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T06:12:19Z)
## Ponytail Diff
Reviewed raw worktree diff (main.rs, config.rs, memb-rag lib.rs, tests, docs). Byte cap counts prefix, brackets, commas and escaped JSON; skipped notes are not marked injected; defaults (750/5/0.60) and validation ranges are consistent; env vars export only when unset. Advisory: invalid MEMB_RETRIEVAL_* env falls back to memb-rag defaults, not the config value, silently.

## Testing Ladder
- unit memb-rag: `cargo test -p memb-rag` ok (9 passed, includes notes_below_the_score_floor_are_dropped_and_top_k_limits_the_seeds)
- component hooks: `cargo test -p memb --test hooks` ok (9 passed, includes a_hook_never_injects_more_than_the_configured_budget_and_skipped_notes_come_later)
- unit config: `cargo test -p memb config` ok (16 passed)
- integration: worker's full workspace run cited, not re-run
- e2e: n/a, floor sweep needs the local model; worker numbers cited

## Positive + Pluto Witness
Positive: all three suites pass on the worktree.
Witnesses: disabling the cap made the hooks test fail (3500 bytes against 3000). Disabling the floor made the memb-rag test fail (lib.rs:1304). Both files restored and hash-verified.
Evidence-file table matches the measurements (30/30 at 0.60; 6/12 off-topic; 0.625 loses one right note).

## Advisory Notes
1. Decision for the user: score_floor default 0.60 was measured on the local EmbeddingGemma model only. Snowflake and loopback cosine ranges are unmeasured; a lower-range backend could silently lose all vector hits. Lexical hits still inject.
2. In hybrid mode the floor changed no injected notes in the measured sweep (lexical fills the seeds).
3. Prove line `cargo test -p memb --test hooks injection` matches zero tests; use the filter a_hook_never.
4. Injection is best-first with skip-and-continue, not strict prefix.

## Verdict: PASS
No P0/P1. Advisory items above. Nothing committed.
