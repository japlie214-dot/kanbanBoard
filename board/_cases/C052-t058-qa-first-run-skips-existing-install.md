---
id: C052
title: "T058 QA: first run skips existing installs (0.21.1)"
kind: qa
author: kb-qa
created_at: "2026-12-01T08:21:14Z"
updated_at: "2026-12-01T08:21:14Z"
tickets:
  - "memberberries/release/T058"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T058\": \"First run must not touch an existing install: skip the bootstrap when the data folder already holds memb data, and never replace an identical stable exe\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T08:21:14Z)
## Ponytail Diff
Small change: setup.rs existing-folder branch (memory.redb or config.toml, no marker: marker only, one notice); main.rs install_stable_exe byte-identical skip with files_identical (length, then 64 KiB blocks). No new MEMB_* env read in release code. Test seams are pre-existing and debug-gated.

## Testing Ladder
- unit / integration: `cargo test -p memb --test setup --locked --offline` with MEMB_* cleared and a temp profile: 21 passed, 0 failed, 3 ignored (throwaway-task tests).
- component: `python scripts/smoke-packages.py` in a temp profile: PASS.
- e2e (temp profiles, throwaway task names, debug copy in scratchpad): fresh folder bootstraps once; populated old-style folder untouched (db hash same, no bin, no task); a second run prints nothing; same-length byte flips at offset 0, 65536 and the last byte are replaced by install-exe.
- Concurrency: 3 rounds of 4 parallel doctor runs on fresh folders: no failure, bin identical to source each round, one task.

## Positive + Pluto Witness
Positive: fresh profile bootstraps once; identical exe left alone; different exe replaced. Witness: populated folder without marker gets no copy, no task, no config; db bytes unchanged.

## Advisory Notes
1. An interrupted first run (config.toml written, process killed before the task step, no marker) is treated as set up and never completes. The notice says nothing was changed, which is inaccurate for that folder. Recovery is `memb setup task`. Consider writing the marker first or moving config last. Decision for the owner.
2. Empty-folder race (pre-existing): no lock around check-then-write, fixed memb.exe.new/.old names. No failure reproduced. A second concurrent starter prints the wrong "set up before first run existed" notice (every round). Consider a create_new lock file.
3. Only memory.redb and config.toml count as existing; store.lock or models alone count as empty.
4. Not verified: junction data folder, read-only populated folder, real redb file, live host start.

Real machine: untouched. MemberBerriesDaemon Running, PID 13348 alive, no throwaway tasks left.

Verdict: PASS
