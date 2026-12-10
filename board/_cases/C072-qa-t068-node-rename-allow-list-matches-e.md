---
id: C072
title: "QA T068: node_rename allow-list matches exactly"
kind: qa
author: kb-qa
created_at: "2026-12-03T03:29:14Z"
updated_at: "2026-12-03T03:29:14Z"
tickets:
  - "memberberries/release/T068"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T068\": \"Tighten the node_rename scan allow-list to token matching (substring matches on whole lines can hide new user-visible sentences)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T03:29:14Z)
## Process & Checkpoint Audit
Ticket in verify; start loaded spec, Prove, nonce. Log steps 1-5 DONE. Planted-line run is in the log (not re-run by QA); evidence file read.

## Ponytail Diff
crates/memb/tests/node_rename.rs only. `line.contains(a)` replaced by `offends(line)`: allowed names masked only as standalone tokens (mask_exact), rest of line rescanned. Whole-line excuses reduced to the 0.24.0 history marker. node-compat-rehearsal.py added to the file skip list. No wording changed. Minimal, stricter.

## Testing Ladder
- unit / integration: `cargo test -p memb --test node_rename --locked --offline` -> 3 passed (0.15 s).
- component / e2e: n/a: <test-only scan of repo files>.

## Positive + Pluto Witness
- Positive: scan passes on the real tree.
- Negative: near-miss test (6 lines, including `max_notes` plus "each note is kept" and `max_notes_limit`) asserts offends=true; pre-fix `contains` would excuse the first line, so the test discriminates. Planted line in wiki/Memory.md:47 failed the scan in the log run.

## Advisory Notes
- Test-only change.

## Verdict: PASS
