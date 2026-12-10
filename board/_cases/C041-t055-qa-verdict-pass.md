---
id: C041
title: "T055 QA verdict: PASS"
kind: qa
author: kb-qa
created_at: "2026-12-01T04:59:12Z"
updated_at: "2026-12-01T04:59:12Z"
tickets:
  - "memberberries/release/T055"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T055\": \"One fixed data folder for every host: doctor warns on a packaged-app redirect or an unset MEMB_DATA_DIR, install docs and installer step set it\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T04:59:12Z)
## Ponytail Diff
Detection is one pure function, data_dir_advice(root, env_set), with no new deps. It checks \packages\ and \localcache\ together, then the unset variable. No false alarm on a fixed MEMB_DATA_DIR (unit test). Warning is Status::Warn. Banner reads only version, store root, curation/auto-apply flags, routine time, cooldown and mirror path; no cli_command, key_file or secrets. utc_stamp verified by unit test (epoch, leap day, 2099-12-31). Nothing padded in T055 scope.

## Testing Ladder
- unit: data_dir_advice, utc_stamp, daemon_banner: 8 passed (cargo test -p memb --bin memb -- data_dir_advice utc_stamp daemon).
- integration: cargo test -p memb --test diag: 6 passed. daemon_task: 2 passed, 1 ignored by design.
- component: daemon routine tests and curation opt-in test pass.
- e2e: python scripts/smoke-packages.py: PASS.
- n/a: full workspace suite (other auditor).
Temp dirs only. Running daemon, real data folder, scheduled task, env vars and installed memb.exe not touched.

## Positive + Pluto Witness
- Positive: fixed temp MEMB_DATA_DIR gives no data dir location line; packaged path warns with the fix, exit success.
- Witness: D:\work\Packages\data with variable set is clean; the warning never yields a failure exit code.
- Gap accepted: the unset-variable branch is unit-tested only (message text and fix string).

## Advisory Notes
1. wiki/Operations.md Console log sample shows "memb daemon 0.19.0 started"; build is 0.20.0. Stale example text.
2. Banner prints the mirror folder path; not a secret, but visible in an open console.
3. Unset branch tested at unit level only.
4. CHANGELOG hedged correctly.

Verdict: PASS
Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t055-qa-evidence.md
