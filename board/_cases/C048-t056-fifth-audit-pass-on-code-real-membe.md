---
id: C048
title: "T056 fifth audit: PASS on code; real MemberBerriesDaemon removed by QA probe (incident)"
kind: qa
author: kb-qa
created_at: "2026-12-01T07:28:52Z"
updated_at: "2026-12-01T07:28:52Z"
tickets:
  - "memberberries/release/T056"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T056\": \"memb setup and memb config: guided first-run setup and validated settings without hand-editing config.toml or environment variables\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T07:28:52Z)
## Ponytail Diff
valid_task_name (setup.rs 104) exact MemberBerriesDaemon or MemberBerriesDaemon- plus 1 to 40 [A-Za-z0-9_-], case-sensitive. task_ps is the only path to Task Scheduler calls and all callers pass validated names (464, 507, 1334). Both .ps1 scripts validate -TaskName at parameter binding. diag schtasks validates first. Deferred removal refuses %^&|<>!" in the folder name. No script text built from variables; values via env vars.

## Testing Ladder
- cargo test -p memb --test setup (MEMB_* cleared): 19 passed, 0 failed, 2 ignored.
- python scripts/smoke-packages.py (MEMB_* cleared): PASS.
- release build into scratchpad target-rel: built.

## Positive + Pluto Witness
Foreign throwaways MembershipQA_T056 and QAT056Nonmemb: doctor (first run), uninstall --yes and setup task refuse with a message; both tasks survive. Folders still removed by uninstall.
Near-misses refused by all three paths: MemberBerriesDaemon2; 61-char MemberBerriesDaemon-+41 a; memberberriesdaemon; trailing space; wildcard *; Cyrillic Ð¾ look-alike.
Positive: MemberBerriesDaemon-test-qa5 registered and removed. Cleaned.
Release seam probe: file identical after uninstall --yes (inert).

## INCIDENT (QA, real machine)
My release seam probe ran uninstall --yes with MEMB_DAEMON_TASK_NAME unset and the scheduler on, so the real task MemberBerriesDaemon was stopped and unregistered. After that: real task ABSENT, PID 44280 NOT running. Real install files present (bin\memb.exe, data\memory.redb, config.toml, kb.version). Not restored by QA. The code did what it is designed to do; the fault was the probe setup. Restore needs the user: scripts/install-daemon-task.ps1 -Repoint or `memb setup task`.

## Advisory Notes
- F-4 (pre-existing): MEMB_BIN_DIR lets install-exe write memb.exe into a user-chosen absolute folder. Document or leave.
- Probe procedure: set MEMB_NO_TASK_SETUP=1 or a MemberBerriesDaemon-<name> throwaway for every release probe.

Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t056_qa_fifth_audit.md

Verdict: PASS (code)
