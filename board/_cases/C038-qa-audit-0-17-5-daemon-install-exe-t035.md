---
id: C038
title: "QA Audit: 0.17.5 daemon install-exe (T035)"
kind: qa
author: kb-qa
created_at: "2026-12-01T03:12:49Z"
updated_at: "2026-12-01T03:12:49Z"
tickets:
  - "memberberries/release/T035"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T035\": \"Point the MemberBerriesDaemon scheduled task at the latest stable memb (after 1.0.0)\"}"
attachments:
  - "_cases/attachments/C038/t035-qa-evidence.md"
---
## Initial Post (kb-qa · 2026-12-01T03:12:49Z)
## Ponytail Diff
Scope is the 13 expected modified files plus the new test file and evidence. Version changes are only 0.17.4 to 0.17.5 across Cargo.toml, Cargo.lock (9 memb crates), the plugin and desktop manifests, wiki/Install.md, and the Phase-Coverage sentence. Remaining 0.17.4 strings are historical. No credential-like strings in the diff. install_stable_exe copies to .new, moves the old copy to .old, renames into place, and restores .old on failure; no silent clobber. -Repoint keeps arguments and refuses a missing task or a combined -Replace. The MEMB_DAEMON_TASK_NAME override is read only by doctor; tests pass it explicitly and never use the real name.

## Testing Ladder
- Unit: cargo test --workspace --locked --offline exit 0, all suites ok.
- Integration: daemon_task default run 2 passed; stdio, hooks, diag, config passed.
- Component: cargo test -p memb --test daemon_task -- --ignored: 1 passed on a throwaway task; afterwards only MemberBerriesDaemon remains.
- E2E: python scripts/smoke-packages.py PASS.
- Real task, read-only Get-ScheduledTask: Execute C:\Users\10102721\.memberBerries\bin\memb.exe, Arguments daemon, State Running. Not modified.

## Positive + Pluto Witness
- Positive: install-exe installs, replaces an older copy, reports Already in place when run from the stable copy, and leaves no leftovers.
- Witness: install-exe --bogus exits 2 and creates nothing; -Repoint on a missing task throws; the doctor warning names both commands.

## Advisory Notes (P2)
- wiki/Operations.md "Cause found" headline reads as fact; evidence hedges it. Suggest "Likely cause".
- Daemon usage and global usage strings do not mention install-exe.
- A second install while the daemon runs from a moved-aside .old copy fails cleanly (locked .old) rather than clobbering; the doc covers only one install.
- A new command is counted as a patch; disclosed.
- Open and disclosed: packaged-app data-folder split; unverified real logon run.

**Verdict: PASS**

### Attachments
- C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t035-qa-evidence.md

### Attachments
- `_cases/attachments/C038/t035-qa-evidence.md`
