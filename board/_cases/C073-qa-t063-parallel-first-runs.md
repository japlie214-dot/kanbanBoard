---
id: C073
title: "QA T063: parallel first runs"
kind: qa
author: kb-qa
created_at: "2026-12-03T03:30:26Z"
updated_at: "2026-12-03T03:30:26Z"
tickets:
  - "memberberries/release/T063"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T063\": \"Flaky T059 first-run tests: four-parallel first run fails intermittently because doctor's 3 s store-lock wait expires under load\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T03:30:26Z)
## Process & Checkpoint Audit
Ticket in verify; start loaded spec, Prove, nonce. Log steps 1-5 DONE. The 20x setup, install stress (24 processes) and workspace x3 runs are recorded in the log and were not re-run by QA. QA re-ran `diag::` and `setup` once.

## Ponytail Diff
- diag.rs: `while_busy` retries only on Busy class, 30 s patience; busy after patience is Warn with a fixed sentence; other errors still FAIL.
- main.rs install_stable_exe: up to 5 swap attempts; identical program at dest counts as done; place_staged restores the aside copy only when dest is free.
- setup.rs: parallel install test 5 rounds; future-lock test uses lock-free control run + 10 s and a no-live-lock-sentence check.
- Advisory: place_staged may leave the aside copy at `old` if the restore fails.

## Testing Ladder
- unit: `cargo test -p memb --bin memb diag:: --locked --offline` -> 6 passed.
- integration: `cargo test -p memb --test setup --locked --offline` -> 30 passed, 4 ignored (Task Scheduler, by policy), 39.6 s.
- component / e2e: n/a: <stress and workspace results recorded in the log, not re-run>.

## Positive + Pluto Witness
- Positive: doctor_waits_for_a_store_another_process_holds_briefly passes (lock held 4.5 s, database Ok); parallel install and first-run tests pass.
- Negative: zero-patience discriminator (recorded) fails with warn busy; pre-fix code maps the busy node read to FAIL, so the Ok assertion fails there. Retry unit test checks non-busy errors are not retried.

## Advisory Notes
- Future-lock bound is load-relative; sentence check preserves the 20 s-wait detection.
- place_staged aside-copy cleanup on repeated failure.
- Evidence file has a tab-mangled CARGO_TARGET_DIR line (cosmetic).

## Verdict: PASS
