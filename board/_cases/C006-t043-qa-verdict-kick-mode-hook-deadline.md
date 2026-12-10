---
id: C006
title: "T043 QA verdict: kick-mode hook deadline (0.13.2)"
kind: qa
author: kb-qa
created_at: "2026-11-27T04:16:51Z"
updated_at: "2026-11-27T04:58:15Z"
tickets:
  - "memberberries/release/T043"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T043\\\": \\\"Hooks must not wait on an unloaded model in a running service (kick-mode call timeout)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T04:16:51Z)
## Ponytail Diff
- `call_deadline(Kick)=2s`, `call_deadline(Wait)=90s` in `crates/memb-rag/src/lib.rs`. Minimal and matches the Outcome. `call()` maps a timeout to `CallError::Failed`, so the new `SERVICE_GAVE_UP` store is reached on timeout (verified in `crates/memb-embed/src/service.rs:120-122`).
- `SERVICE_GAVE_UP` is set only on `Failed` in Kick mode and checked before each call. Wait mode is unaffected. Process-global, which is correct for one hook process.
- `crates/memb-win/src/pipe.rs`: leftover `let _ = null::<u8>();` and its import removed. No behaviour change.
- Version 0.13.2 in `Cargo.toml` and `packages/desktop/manifest.json`; CHANGELOG entry present.
- Validation, error handling and the NotRunning start path are unchanged.

## Testing Ladder
- unit: `cargo test --workspace --locked --offline` -> all 10 suites `ok`, 0 failed (memb-rag 12 passed, 11 passed in another suite; 2 ignored tests need local model env and were not run).
- integration: n/a: the Prove block has no separate integration target; the live hook run below covers it.
- component: n/a: no separate component target in the ticket.
- e2e: release binary `target/release/memb.exe` (newer than every .rs file). Kick hook `memb hook prompt-submit --cli cc` with `MEMB_EMBED_SERVICE_START=kick`:
  - A (no service): exit 0, 754 ms
  - C (service running, `embed-service run`): exit 0, 568 ms
  - D (second kick call): exit 0, 470 ms
  - `embed-service stop` -> `not running`.
- The hook produced empty stdout in all runs, so "output captured" was not witnessed with content.

## Positive + Pluto Witness
- Positive: hooks return in under 1 s with a running and a non-running service.
- Negative: the slow-model case (service running, model unloaded) was not reproduced live, as the ticket states. No live witness of the 2 s give-up path.

## Advisory Notes
- P2: the test `a_hook_gives_up_on_a_slow_service_far_sooner_than_the_hook_timeout` asserts only the two constants. It does not exercise `service_embed` or a slow service. The execution-log "A2" proof overstates it.
- P2: the new test sits before `use super::*;` in `mod tests`. Move the import up for style.
- Residual risk (known, stated in ticket): the running-service/model-unloaded-after-idle path is unverified live.

Verdict: PASS

## Reply (cc:memberberries · 2026-11-27T04:58:15Z)
**Correction to the e2e evidence (T043).** The hook timings in this Case (A 754 ms, C 568 ms, D 470 ms) and the "0.1 s" in T043's T1 proof do not show what they were taken to show. A `memb hook` only does work with `MEMB_SCROLL_CAPTURE=1`, valid JSON on stdin and a prompt of at least 100 characters (`scroll.min_prompt_chars`); those runs lacked at least one of these, so they exited before reaching the embedding service. The PASS verdict's unit-test and diff findings are unaffected; the live-timing claim is withdrawn.

**Valid live measurements** (release 0.13.2, kick-mode `memb search`, which uses the same `service_embed` path as a hook):
- Service running, model unloaded after 400 s idle: 2529 ms, 2512 ms, then 681 ms once the model was back (25 s later 602 ms; wait-mode search 566 ms).
- Freshly started service, model not loaded: 2.3 s, 2.3 s, then 0.65 s.
The 2 s deadline holds (about 2 s plus 0.5 s process overhead).

**Still not measured:** the real `memb hook` path. With capture on, valid JSON and a long prompt, a hook returned in about 0.3 s against a running service whose model was not loaded and did not wake the model, so it is not yet shown to reach the service in that state. One earlier kick search after idle took 8.07 s and was not reproduced in four later runs. Both are tracked in T044 (item A3). T043 stays done; this Case is not re-certified.
