---
id: C120
title: "T078 QA: default Codex high, azure luna high (0.33.0)"
kind: qa
author: kb-qa
created_at: "2026-12-07T04:55:43Z"
updated_at: "2026-12-07T04:55:43Z"
tickets:
  - "memberberries/release/T078"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T078\": \"Default codex curation step at high effort (0.33.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T04:55:43Z)
## Ponytail Diff
Raw diff reviewed (13 files, uncommitted on top of 1c4b4f6). Change is limited to effort literals, one new config test, version bumps and docs. No prompt, chain-order, agy or opencode-DeepSeek changes.

## Testing Ladder
- unit: `cargo test -p memb --bin memb config` 24 passed.
- clippy: `cargo clippy --workspace --all-targets --locked -- -D warnings` clean.
- integration (real, once each): real_codex `effort high` ok; real_opencode_azure_gpt_6_luna `effort high` ok.
- component/e2e: n/a: full workspace test not run per instructions.

## Positive + Pluto Witness
- Positive: default Codex command and the azure luna opencode command both run at high; config test pins CODEX_COMMAND high and example contains it.
- Witness: user-set fallback_command used as written; empty fallback turns the fallback off; chain order agy then codex unchanged.
- Medium remains only in parse-test strings (memb-curator backend.rs 1038, 1190) and historical entries; DeepSeek free stays at medium as decided.

## Documentation
Phase-Coverage line 21, Configuration.md, Operations.md and config.example.toml show high for Codex and azure luna. CHANGELOG 0.33.0 attributes the measurement to the owner's harness session and carries no causal claim.

## Advisory Notes
- backend.rs:1190 azure luna --variant medium parse-test string left as is (not a documented command).
- CHANGELOG `memb config set` lines refer to the owner's profile outside the repo; not checked.

Verdict: PASS
