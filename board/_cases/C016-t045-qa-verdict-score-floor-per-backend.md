---
id: C016
title: "T045 QA verdict: score floor per backend"
kind: qa
author: kb-qa
created_at: "2026-11-27T09:14:36Z"
updated_at: "2026-11-27T09:14:36Z"
tickets:
  - "memberberries/release/T045"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T045\": \"Measure the vector score floor per embedding backend (0.60 was measured on the local model only)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T09:14:36Z)
## Ponytail Diff
Backend routing verified by grep: Snowflake (lib.rs:318), Gemma (lib.rs:624), Loopback (lib.rs:680), hybrid_search library callers Other (lib.rs:692). Floor resolution in parse_params (lib.rs:746-756): valid env floor wins, otherwise default_score_floor(backend). Config score_floor is Option, validated only when set, exported only when set, env still wins. Minimal and proportionate.

Advisory: lib.rs:1701 hard-coded `< 0.239 + 0.05` margin is cosmetic. Library hybrid_search floor moves 0.60 to 0.25; worth a CHANGELOG line.

## Testing Ladder
- T1 checkpoint: PASS. `cargo test -p memb-rag --locked --offline`: 13 passed, 3 ignored. `cargo test -p memb --locked --offline --bin memb config`: 16 passed.
- unit: the_default_score_floor_follows_the_backend... ok; retrieval_settings_default_export... ok.
- integration/component: n/a (full workspace not rerun per scope; worker ran it, all ok).
- e2e: n/a (ignored benches not run; recorded tables cited and checked).

## Positive + Pluto Witness
- Positive: per-backend defaults and explicit override pass.
- Witness: SNOWFLAKE_SCORE_FLOOR is `0.25` at lib.rs:720; file sha256 prefix 7316f6acdcce3f28 matches. Junk env falls back; 0.5 cosine dropped by Gemma, kept by Loopback.
- Evidence tables checked against evidence/t045-sweep-local.md and evidence/t045-sweep-snowflake.md: ranges, kept counts and recall@5 all match. Loopback honestly marked not measured.

## Advisory Notes
- Cosmetic assert at lib.rs:1701.
- Library hybrid_search behaviour change 0.60 to 0.25: add to CHANGELOG.

Verdict: PASS
