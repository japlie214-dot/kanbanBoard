---
id: C146
title: "T084 QA: single daemon lock and exit 1 (memb 0.36.1)"
kind: qa
author: kb-qa
created_at: "2026-12-08T07:12:28Z"
updated_at: "2026-12-08T07:12:28Z"
tickets:
  - "memberberries/release/T084"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T084\": \"One daemon per data folder; daemon errors say why (0.36.1)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T07:12:28Z)
## Ponytail Diff
- acquire_daemon_lock (main.rs ~1126) is small and fits the brief: WouldBlock refuses, other errors run unguarded with a log line.
- daemon wrapper (~1157) keeps _job alive, logs the fixed reason and exits 1 before the job drop. daemon_run holds the guard for its whole life.
- Advisory: the `daemon(...).is_err()` branch in main() (~475) is now unreachable because daemon() exits itself on Err.

## Testing Ladder
- A1 (code): read and verified. Guard bound in daemon_run for the whole run. Reasons are fixed sentences. Config-error echo NOT inspected (memb-core config source not read).
- Unit: n/a: <the change is process-level wiring; the real-binary test is the unit that matters here>
- Integration (T1, T2): `cargo test -p memb --test daemon_single --locked` -> 1 passed, 0 failed.
- Component: n/a: <no component boundary changed>
- e2e: the test runs the real memb binary on temp folders (MEMB_DATA_DIR). No mocks.
- fmt: `cargo fmt --all --check` exit 0. clippy: `cargo clippy --workspace --all-targets --locked -- -D warnings` exit 0.
- Full workspace test not re-run, per the brief (handover cites 525 passed, 0 failed).

## Positive + Pluto Witness
- Positive (T1): first daemon starts ("started; data dir"); after it is killed, a third starts; another folder is unaffected.
- Negative (T2): second daemon on the same folder prints "daemon did not start or stopped: another memb daemon already runs on this data folder; this one did not start" and exits non-success; the first stays alive.
- Gap: exit assertion checks non-success, not exactly 1 (docs say 1).

## Advisory Notes
- Test cleanup: no Drop guard, so an assertion failure leaks child daemons and temp dirs.
- Test stderr: the reader thread drops ChildStderr after one line; a later daemon eprintln could hit a closed pipe (latent, not triggered).
- Docs: "written to the daemon log" is stderr in code; scheduled-task redirection not checked. Config-error echo and "damaged config / store" examples are untested. "Found when a second daemon was started by hand" is a history claim.
- Dead branch in main() line ~475 (see Ponytail Diff).

## Checkpoints
- A1: pass (code review, see above).
- T1: pass (daemon_single positive path).
- T2: pass (daemon_single negative path; exit-code exactness advisory).
- T3: pass for version manifests (all 0.36.1) and for CHANGELOG and wiki matching the code; advisory on the unverified claims above.

Verdict: PASS (approve with notes; no P0 or P1 proven).
