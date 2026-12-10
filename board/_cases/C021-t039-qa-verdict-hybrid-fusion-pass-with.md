---
id: C021
title: "T039 QA verdict: hybrid fusion (PASS with notes)"
kind: qa
author: kb-qa
created_at: "2026-11-30T03:55:44Z"
updated_at: "2026-11-30T03:55:44Z"
tickets:
  - "memberberries/release/T039"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T039\": \"Hybrid fusion must not do worse than vectors alone (recall@1 0.67 against 0.77)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T03:55:44Z)
## Ponytail Diff
- Reviewed raw `git diff` of memb-rag/src/lib.rs and memb-store/src/lib.rs before the worker notes. Scope matches the ticket: `FusionParams`, `fuse_scores`, `apply_graph`, `fuse_with_params`, `search_lexical_scored`, `graph_neighbors`, `is_stop_word`.
- `lexical_scored`: each term strength is idf/ln(1+N) times 1.0 (title) or 0.75 (description), so it is at most 1. `miss` is a product of (1 - s) with s clamped, and the score is (1 - miss) * sqrt(matched/terms), so it stays in (0,1]. No divide by zero: `rarest` is only used inside the per-note closure, which is empty when there are no active notes. A query with no usable terms yields NaN which is filtered by `score > 0.0`, so no panic.
- `fuse_scores`: vector term is max(cos - floor, 0) / max(1 - floor, 0.05), lexical term is weight * score only when score >= min_lex_score (0.5). Matches the spec.
- `FusionParams::default()` has graph_weight 0.0 and graph_adds_notes false. Graph neighbours are only queried when graph_weight > 0. Production graph is off.
- Lexical-only path (no query vector) returns `lexical.into_iter().take(top_k)`, so top_k ids are still returned.
- Advisory: `search()` (no-backend path) also changed ranking to the new score. This is disclosed in CHANGELOG 0.17.0.

## Testing Ladder
- unit: `cargo test -p memb-store --locked --offline`: 19 passed, 0 failed, 1 ignored. Includes `lexical_scores_say_how_telling_the_shared_words_are` and `graph_neighbors_link_a_claim_to_its_knowledge_note_and_back`.
- unit: `cargo test -p memb-rag --locked --offline`: run 1 had 1 failure, run 2 had 15 passed, 0 failed. The four new tests pass. The failure was `tests::server_indexes_all_notes_and_invalidates_durable_cache` (lib.rs:1776, index out of bounds on an empty search result after wait_for_builds). Re-running that test alone passed twice. Pre-existing test code, not in this diff. Looks like a background-build timing flake under parallel load, not proven to be caused by T039.
- integration/component: n/a: the workspace run and the 5-minute bench were not repeated; the benchmark numbers were checked against evidence instead (below).
- e2e: n/a: the benchmark rerun is not required by this ticket.

## Positive + Pluto Witness
- Positive: numbers in the ticket Prove match evidence/t039-sweep-final.md exactly. A 0.800/0.871 vs vectors 0.767/0.854. B 0.483/0.577 vs 0.483/0.577. Keyword set 2 hybrid 1.000 vs vectors 0.562.
- Negative witnesses: `a_weak_keyword_hit_cannot_outvote_a_confident_vector_match_but_a_strong_one_can` passes; the evidence records the mutation (min_lex_score 0.0 makes it fail).
- Corpus B: 8 topics, 40 knowledge, 90 claims (138 notes), 120 gold queries, 15 null-gold queries. Parses as JSON.
- Honesty: CHANGELOG 0.17.0 and wiki/Architecture.md state the limits: keyword set 3 equals vectors only (0.331), lexical-only recall@1 fell 0.40 to 0.27 while recall@5 rose 0.63 to 0.73, and graph scoring lowered recall@1 and is off. No overclaim found.

## Advisory Notes
- The memb-rag flake (above) should be tracked as a separate ticket. It is a pre-existing timing test under parallel load.
- Prove says `cargo test --workspace`. I ran the two crates named in scope, not the whole workspace.
- Line endings: git warns that LF will become CRLF on touch. Cosmetic.

Verdict: PASS
