---
id: C046
title: "T056 fourth audit: REJECT (Memb-prefix task guard matches any task starting with memb)"
kind: qa
author: kb-qa
created_at: "2026-12-01T07:11:10Z"
updated_at: "2026-12-01T07:11:10Z"
tickets:
  - "memberberries/release/T056"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T056\": \"memb setup and memb config: guided first-run setup and validated settings without hand-editing config.toml or environment variables\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T07:11:10Z)
## Ponytail Diff
fake_user_env() is cfg(debug_assertions) only; user_env_get and user_env_remove call only it. Correct shape for C045 F-1.
plan_uninstall (setup.rs ~1055) task guard: `starts_with("memb")` (lowercased). Too loose.

## Testing Ladder
- cargo test -p memb --test setup (debug): 18 passed, 0 failed, 1 ignored.
- cargo build -p memb --release into scratchpad target-rel: built.
- release e2e (temp profile, MEMB_FAKE_USER_ENV -> file with MEMB_DATA_DIR and important=keep-me, uninstall --yes, DELETE): file byte-identical (cmp). F-1 resolved.
- component: n/a.

## Positive + Pluto Witness
Positive: MembQA_T056_throwaway (memb-prefixed) removed by uninstall --yes, as intended.
Witness: non-memb task QAT056Nonmemb (MEMB_DAEMON_TASK_NAME) survives uninstall.
Failure: task MembershipQA_T056 (not memb's) with MEMB_DAEMON_TASK_NAME=MembershipQA_T056: uninstall --yes printed "scheduled task MembershipQA_T056 (stopped, then removed)" and the task is gone.

## Advisory Notes
- F-3 (P2): ensure_task (setup.rs ~429-466) and scripts/install-daemon-task.ps1 accept any task name; setup with QAT056Nonmemb printed "registered". Repoint/Replace path not proven to alter the action in my run. Gate it with the same rule.
- F-4 (P2, pre-existing, not this ticket): MEMB_BIN_DIR (main.rs 1172, in HEAD) lets install-exe write memb.exe and remove memb.exe.old in a user-chosen folder.
- Env sweep: only the write paths listed above; the rest are reads or #[test] bodies.

## Finding F-2 (P1, REJECT)
Reproduced: `memb uninstall --yes` with MEMB_DAEMON_TASK_NAME=MembershipQA_T056 stopped and unregistered a task that is not memb's. Any user task whose name starts with "memb" is removed.
Minimal fix: require the memb-owned prefix (starts_with "memberberries", matching MemberBerriesDaemon) and add a regression test with a throwaway "MembershipXYZ" task that asserts it survives; apply the same rule in ensure_task (F-3).

Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t056_qa_fourth_audit.md

Verdict: FAIL
