---
id: C054
title: "T059 QA verdict: FAIL (2 P1, 1 P2)"
kind: qa
author: kb-qa
created_at: "2026-12-01T08:44:30Z"
updated_at: "2026-12-01T08:44:30Z"
tickets:
  - "memberberries/release/T059"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T059\": \"First run robustness: an interrupted bootstrap must complete next time, concurrent first runs must not race, and the notice must say what actually happened\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T08:44:30Z)
## Ponytail Diff
12 tracked files plus evidence, +373/-37. setup.rs first_run_with / take_lock / LockGuard and main.rs install_stable_exe read against the claim. No new MEMB_* env read in release code.

## Testing Ladder
- unit `cargo test -p memb --bin memb setup` (temp profile, MEMB_* cleared): 17 passed.
- integration `cargo test -p memb --test setup`: 25 passed, 4 ignored (ignored not run; no throwaway tasks created).
- `python -I scripts/smoke-packages.py <temp>`: PASS.
- debug binary break-it in temp profiles (MEMB_NO_TASK_SETUP=1, throwaway name, MEMB_DATA_DIR unset):
  - lock path is a directory: loud accurate notice, no marker. OK.
  - lock with mtime +1 day: 21 s silent wait, lock not taken over, no marker. DEFECT F1.
  - fresh profile with leftover memb.exe.old.*/new.* in bin: no exe copied, so cleanup not reached. Unverified.
  - started marker + empty config.toml: resumed, kept, correct.
  - started marker + half-written config.toml: kept, doctor FAIL "config.toml is not valid", notice says "kept". DEFECT F3.

## Positive + Pluto Witness
Positive: fresh run, resume with config, stale lock at 180 s, smoke PASS.
Witness: future-mtime lock (F1), half-written config on resume (F3), directory lock (loud notice, correct).

## Findings
- P1 F1 setup.rs lock_age(): future mtime returns None, so the lock is never stale; every data-folder command then waits 20 s silently and the bootstrap never completes until .first-run-lock is removed by hand. Fix: treat a future mtime (duration_since Err) as stale, or bound it.
- P1 F2 main.rs install_stable_exe (~1202-1226): removes memb.exe.old.* and memb.exe.new.* with raw std::fs::remove_file, not the T056 guard (setup.rs safe_remove/guard). The claim requires the guard. Fix: route each removal through guard(bin, path). Runtime not reproduced (no exe copy in the test).
- P2 F3 setup.rs resume: a half-written config.toml is kept with no validation and the notice says "kept". Config write is not temp+rename. Fix: write via config.toml.tmp then rename; on resume report a parse failure.

## Advisory Notes
Takeover race (two starters both removing a stale lock) is by design but untested. Drop-time owner check is read-then-remove (narrow TOCTOU). Uninstall OWN_ENTRIES path and hook bootstrap skip were verified by code reading only.

## Real Machine
PID 13348 alive, MemberBerriesDaemon Running, no throwaway tasks. Nothing run against the real profile.

Verdict: FAIL
