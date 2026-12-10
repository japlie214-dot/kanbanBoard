# T035 QA evidence (kb-qa, 2026-12-01)

## T1 checkpoint

Scope and version: `git status` shows only the 13 expected modified files plus `crates/memb/tests/daemon_task.rs` and `evidence/t035-daemon-task.md`. Every version change is 0.17.4 -> 0.17.5 (Cargo.toml, Cargo.lock 9 memb crates, the three plugin manifests, desktop manifest, Install.md, Phase-Coverage.md). Remaining `0.17.4` strings are historical (evidence/t013-hosts.md, wiki/Hooks.md, CHANGELOG 0.17.4 entry). No credential-like strings in the diff.

Real task (read-only Get-ScheduledTask): MemberBerriesDaemon, Execute `C:\Users\10102721\.memberBerries\bin\memb.exe`, Arguments `daemon`, logon trigger, State Running, LastTaskResult 267009. Not modified by QA.

Commands run:

| command | result |
|---|---|
| `cargo test --workspace --locked --offline` (background) | exit 0; every suite `ok`, no FAILED |
| `python scripts/smoke-packages.py` | PASS, exit 0 |
| `cargo test -p memb --test daemon_task --locked --offline -- --ignored` | 1 passed (throwaway task `MemberBerriesDaemonTest<pid>`); afterwards only `MemberBerriesDaemon` remains in the scheduler |

## Ponytail Diff

- `install_stable_exe`: copies to `memb.exe.new`, moves an existing `memb.exe` to `.old`, renames `.new` into place, restores `.old` if the final rename fails, and returns Ok without changes when source and destination canonicalize to the same file. No silent overwrite of the destination. Safe.
- `-Repoint` keeps the existing arguments unless `-MirrorOut` is given; refuses a missing task and `-Replace` with `-Repoint`. Read the script: `$arguments` is defined before the branch (line 56), so the mirror case is correct.
- Doctor `MEMB_DAEMON_TASK_NAME` override: only read by doctor; the tests always pass it and the `ps` helper passes `-TaskName` explicitly. The real task name is not reached by any test.
- Minimality: no validation dropped; the bin-dir validation (absolute `MEMB_BIN_DIR`) is kept.

## Testing Ladder

- Unit: 44 memb unit tests, plus all crate unit tests, passed.
- Integration: `daemon_task.rs` default run 2 passed; `stdio`, `hooks`, `diag`, `config` passed.
- Component: `daemon_task` ignored test passed (install-exe, replacement, idempotence, usage error, task repoint, doctor warn and ok).
- E2E: smoke-packages PASS (three packaged binaries, ten-tool list).

## Positive + Pluto Witness

- Positive: install-exe installs; second run replaces an older copy; running the stable copy reports "Already in place"; no `.new` or `.old` leftovers.
- Witness (negative): `install-exe --bogus` exits 2 and creates nothing; `-Repoint` on a missing task throws; the doctor warning on a missing program names both commands (asserted in the throwaway test).

## Advisory Notes

1. `wiki/Operations.md` headline "Cause found on 2026-12-01" states the packaged-app redirection as fact. The evidence file correctly hedges it ("supported by the rows above, not by Microsoft documentation"). Suggest "Likely cause (probes)".
2. Help text is not updated: the daemon usage line (main.rs ~277) and the global usage string (~336) do not mention `install-exe`.
3. Repeat install while the daemon runs from a moved-aside `.old` copy: `remove_file(.old)` fails on the locked file, then rename of the destination onto `.old` fails. The result is a clean error with nothing clobbered, but the doc's "works while the daemon runs" covers only one install. Worth a sentence in Operations.md.
4. Version class: a new command is counted as a patch; the CHANGELOG discloses it. Owner may prefer minor under the project's rule.
5. Disclosed and open: data-folder split between the packaged app and Task Scheduler (evidence "Not covered"), and the unverified real logon run.

None of the advisories is P0/P1.

Verdict: PASS
