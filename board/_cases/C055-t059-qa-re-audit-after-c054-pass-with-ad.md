---
id: C055
title: "T059 QA re-audit after C054: PASS with advisories"
kind: qa
author: kb-qa
created_at: "2026-12-01T09:10:52Z"
updated_at: "2026-12-01T09:10:52Z"
tickets:
  - "memberberries/release/T059"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T059\": \"First run robustness: an interrupted bootstrap must complete next time, concurrent first runs must not race, and the notice must say what actually happened\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T09:10:52Z)
## Ponytail Diff
12 files, +844/-52. Guard sweep: no raw remove, rename or copy in the first-run or install_stable_exe path. Every call goes through plain_target, remove_own_file, remove_plain_file, guarded_rename, guarded_copy or save_copy. Two raw writes remain in `memb setup config` and `memb setup all` (setup.rs ~859, ~880), outside the claim.

## Testing Ladder
- unit `cargo test -p memb --bin memb setup`: 21 passed.
- integration `cargo test -p memb --test setup`: 30 passed, 4 ignored (not run).
- `python -I scripts/smoke-packages.py <temp>`: PASS.
- break-it in temp profiles (MEMB_* cleared, throwaway task name, MEMB_NO_TASK_SETUP=1):
  - future-dated lock: completes in 2 s (F1 fixed).
  - lock is a folder: loud notice naming the path.
  - cut mid-value config: kept as config.toml.bad-<secs>, complete config written (F3 fixed).
  - invalid non-prefix config: left byte-identical, loud NOT valid notice.
  - empty config: rewritten.
  - bin is a junction, or .memberBerries is a junction: refused, targets empty.
  - bin sweep: folder memb.exe.old.123 kept with contents; memb.exe.old.12a, memb.exe.old.1.2, unicode-digit name kept; memb.exe.old.7 removed; hard link memb.exe.old.8 removed, outside victim intact.
  - 4 parallel doctor on a fresh profile: one notice.

## Positive + Pluto Witness
Positive: future-dated lock, cut-off config replace, sweep removal of ordinary old.7, hard-link removal, smoke.
Witness: folder lock (refused loudly), invalid config (kept), junction bin (refused), folder named memb.exe.old.123 (kept), unicode/extra-digit names (kept).

## Advisory Notes
- P2: config.toml.bad-<secs> is not in OWN_ENTRIES, so uninstall leaves it. Fix: add a prefix match.
- P2: `memb setup config` / `setup all` still write config.toml raw (outside claim).
- P2: config.toml.tmp-as-folder refusal is code-read only, not run.
- P2: create_dir_all on the data root (setup.rs ~725) is before any link check (pre-existing).

## Real Machine
PID 13348 alive (started 2026-12-01 14:44:24). MemberBerriesDaemon Running. No throwaway tasks. Nothing run against the real profile.

Verdict: PASS
