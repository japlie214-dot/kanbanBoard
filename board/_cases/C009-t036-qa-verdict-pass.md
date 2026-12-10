---
id: C009
title: "T036 QA verdict: PASS"
kind: qa
author: kb-qa
created_at: "2026-11-27T06:08:49Z"
updated_at: "2026-11-27T06:08:49Z"
tickets:
  - "memberberries/release/T036"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T036\": \"Never block a search on building the vector hot set (13 s for 30 notes, 150 s for 470)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T06:08:49Z)
## Ponytail Diff
Raw diff reviewed first. hot_set_batch saves in chunks of 16 and returns Ok(None) on a failed chunk without writing a hot-set row. hot_set_nowait returns Complete or Partial; background thread only when set_background_build(true), which only `memb mcp` sets (main.rs:335; hooks and CLI return earlier). In-progress guard is a set under a lock with a Drop guard, so it is released on every exit path. Store clone is a path handle; with_db opens its own DB per call. Changed snowflake and server tests keep every original assertion; they add a background build and wait_for_builds. Advisory only: the process-wide flag could leak if a test panics between set and reset.

## Testing Ladder
- unit: cargo test -p memb-rag --locked --offline = 11 passed, 0 failed, 3 ignored (as expected).
- unit: cargo test -p memb-embed --locked --offline = 29 passed, 0 failed, 1 ignored.
- integration: n/a (full workspace suite not run; worker reported all ok).
- component: n/a.
- e2e: n/a for the ignored real-model test (not run; worker numbers cited).
- mutation: not run (turn limit). No source file was modified in this audit.

## Positive + Pluto Witness
Positive: background build completes and the complete set appears; every note embedded once; resume embeds only the 25 remaining of 41. Witness: failed chunk leaves no hot-set row; hook/CLI search embeds nothing and starts no build; snowflake failure falls back to lexical; loopback server without model identity stays lexical. Worker real-model numbers (not re-run, cited from evidence/t036-hot-set-background.md): first search 0.51 s vs about 33 s blocking; build 33.0 s; search after 0.32 s with vector match first.

## Advisory Notes
- Versions 0.14.0 consistent in Cargo.toml, Cargo.lock (workspace crates), and the four packages/ manifests; CHANGELOG has 0.14.0.
- Evidence file consistent with the code. QA evidence written to evidence/t036-qa.md.
- Mutation check and the real-model test were not re-run; recommend a follow-up mutation check.

Verdict: PASS
