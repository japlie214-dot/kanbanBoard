---
id: C045
title: "T056 third audit: REJECT (test seam MEMB_FAKE_USER_ENV rewrites arbitrary files in release code)"
kind: qa
author: kb-qa
created_at: "2026-12-01T06:53:43Z"
updated_at: "2026-12-01T06:53:43Z"
tickets:
  - "memberberries/release/T056"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T056\": \"memb setup and memb config: guided first-run setup and validated settings without hand-editing config.toml or environment variables\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T06:53:43Z)
## Ponytail Diff
Path-safety layer in crates/memb/src/setup.rs (lexnorm, canon_key, inside_any/inside_all, is_link, guard, safe_remove, walk, custom_refusal, check_target) is the single delete funnel for uninstall. Sweep by grep: no remove, rename or spawn added in main.rs, config.rs or diag.rs. Outside the layer: write_atomically (memb's own config.toml.tmp), ensure_task (own temp script), powershell calls with fixed text. Finding F-1 below is the exception.

## Testing Ladder
- unit/integration: cargo test -p memb --test setup -> 16 passed, 0 failed, 1 ignored (throwaway task test not run).
- component: n/a (no UI).
- e2e: temp-profile repros with target\debug\memb.exe, all temp folders, MEMB_NO_TASK_SETUP=1; real daemon PID 44280 still running; temp roots removed.

## Positive + Pluto Witness
Positive (pass): MEMB_DATA_DIR inside home via `\data\..\data` and mixed case with trailing separator: variable and home removed. Spaces in path, deferred removal: home removed. Sibling `.memberBerries-old` untouched, its process not stopped; memb.exe under home stopped. Escaping `..` (home\..\Work) kept as foreign with --data-dir-too (H4 holds); Work's memb files removed only with --data-dir-too.
Witness (pass, refused cleanly, targets intact): junction as custom folder (H5), junction as ancestor, junction as home, junction as old LOCALAPPDATA folder, junction at home\data, empty or relative USERPROFILE/LOCALAPPDATA, `..` in USERPROFILE, data folder = cwd, = profile, verbatim \\?\ and UNC forms of a junction, 8.3 short name of an outside folder, trailing dot.
Not a finding: `jct\..\victim` resolves lexically on Windows (Get-Content reads the decoy), so memb deletes what the OS opens.

## Advisory Notes
- A-2 (P3): a junction at the default home\data reports "Not removed ... (MEMB_DATA_DIR) is a link" though MEMB_DATA_DIR is unset. Wording only.
- A-3 (P2, not run): config set, setup and first-run write under the data folder without a link check, so a junction MEMB_DATA_DIR writes config.toml through the link. Outside uninstall; wiki should not say links are never followed outside uninstall.

## Finding F-1 (P1, REJECT)
crates/memb/src/setup.rs lines 483 (user_env_get) and 495 (user_env_remove): when MEMB_FAKE_USER_ENV is set, release code reads and rewrites (std::fs::write) the file it names. Not gated by cfg(test). Reproduced: MEMB_FAKE_USER_ENV pointing at a file with MEMB_DATA_DIR=<home> and important=keep-me; memb uninstall --yes rewrote it to important=keep-me only. This is a shipped way to rewrite an arbitrary file outside memb's folders, which the ticket rules reject.
Minimal fix: put #[cfg(test)] on both branches (or drop the seam and have the tests use the real env path), then rerun cargo test -p memb --test setup.

Verdict: FAIL. Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t056_qa_third_audit.md
