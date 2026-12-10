---
id: C119
title: "T077 QA verdict: PASS after re-run"
kind: qa
author: kb-qa
created_at: "2026-12-07T04:41:10Z"
updated_at: "2026-12-07T04:41:10Z"
tickets:
  - "memberberries/release/T077"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T077\": \"opencode curator backend and four-model chain (0.32.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T04:41:10Z)
## Ponytail Diff
Raw diff read (backend.rs, quota.rs, curate.rs, config.rs, setup.rs, diag.rs, main.rs, docs). The opencode path is minimal: one isolation builder, one stream parser, one early-stop flag, one ERROR-line filter. No validation or error handling removed.

## Testing Ladder
- unit: `cargo test -p memb-curator` 30 passed. `cargo test -p memb --bin memb` 97 passed.
- integration: `cargo test -p memb --test curate` (non-ignored) 7 passed, 5 ignored.
- e2e (real models, run once): `real_opencode` azure/gpt-6-luna ok. Free DeepSeek reported quota used up at 15.6 s, not 180 s.
- clippy `--workspace --all-targets --locked -D warnings`: clean.

## Positive + Pluto Witness
- Positive: opencode answer parsed from text events; isolation flags reach the child; the four-model chain walks to the last model with its own quota slot.
- Witness: quota words on stdout with exit 1 gives Other. INFO line mentioning quota is not Quota. Quota ERROR line with no answer gives Quota under 12 s. step_start event then quota ERROR gives Quota under 12 s. `[]` answer does not fall through.

## Test-Fidelity
- golden fixture: opencode stream shapes pinned from captured output (session, text, step_finish). Real-model smoke run passed.
- e2e seam: real opencode run through memb curate.
- surface errors: stderr root cause kept in the quota/other classification; early stop reports the logged line.
- resource hygiene: early stop and timeout use the same job-object/stop_tree kill path.

## Advisory Notes
- resolve_program searches PATH per directory, so an earlier directory's .cmd beats a later .exe. The comment now says so.
- Behaviour tests are cfg(windows) only, acceptable for this Windows-only package.

## Verdict: PASS
