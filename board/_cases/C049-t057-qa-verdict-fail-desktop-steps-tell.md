---
id: C049
title: "T057 QA verdict: FAIL (desktop steps tell the user to delete)"
kind: qa
author: kb-qa
created_at: "2026-12-01T07:55:11Z"
updated_at: "2026-12-01T07:56:08Z"
tickets:
  - "memberberries/release/T057"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T057\\\": \\\"Host verification pass on the 0.21.0 packages: Codex and Antigravity install, cross-host recall, restart, forget and uninstall (isolated)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T07:55:11Z)
## Ponytail Diff
- Diff is evidence-only: evidence/t013-hosts.md (+77, section "T057: 0.21.0 package pass") and wiki/Hooks.md (one sentence changed). No code changed. Shape is fine.
- No credential or auth value in the diff. The copied Codex auth is only mentioned as "auth copied, never printed".

## Testing Ladder
- unit: n/a: docs and evidence only.
- integration: n/a: no code seam changed.
- component: n/a: no UI changed.
- e2e: n/a: the host runs are evidence claims, checked below by hash and version only; transcripts not re-run.
- Hash check: recomputed sha256 of dist/memb-codex.zip, dist/memb-agy.zip, dist/memb.plugin match dist/SHA256SUMS.txt exactly (439ce10a..., 0c268d51..., 45989b28...).
- Version check: each package unzipped to a scratchpad folder; server/memb.exe --version under env -i with USERPROFILE, APPDATA, LOCALAPPDATA, MEMB_DATA_DIR set to scratch folders and MEMB_NO_FIRST_RUN=1, MEMB_NO_TASK_SETUP=1, MEMB_NO_TASK_START=1, MEMB_DAEMON_TASK_NAME=MemberBerriesDaemon-test-qa. Output "memb 0.21.0" for codex, agy and plugin packages. The scratch data, home and appdata folders stayed empty.
- Real machine (read-only): Get-ScheduledTask MemberBerriesDaemon State = Running. Daemon process memb.exe PID 13348 (started 2026-12-01 14:44:24) from C:\Users\10102721\.memberBerries\bin\memb.exe, still running. User MEMB_DATA_DIR unchanged. memory.redb size 2850816. .first-run-done absent (matches the disclosed T058 finding).

## Positive + Pluto Witness
- Positive: host claims (Codex 0.156.0 and agy 1.5.20 recall in both directions, fresh-process recall, retract, uninstall) are present in the evidence section with transcripts and results; not re-run here.
- Negative witness: the evidence records the fact-without-parents rejection and the empty-search result after retract. Those witnesses are present.

## Defect (P1, blocks certification)
- evidence/t013-hosts.md, section "Steps for the user: Claude Code desktop and Cowork", step 2 says: "Remove the installed memb plugin and install ... memb.plugin (version 0.21.0 ...)". This tells the user to delete something. The acceptance requirement is that the copy-paste steps must not tell the user to delete anything.
- Minimal fix: replace step 2 with: "Install C:\Projects\memberBerries\dist\memb.plugin (version 0.21.0, SHA-256 45989b28...) through the plugin manager the same way you installed 0.18.0, then check it shows 0.21.0. Do not remove the existing plugin; if the manager offers only remove, stop and ask." Re-check that no other step in that section tells the user to delete.

## Advisory Notes
- Overview text in the wiki sentence and the ticket Outcome says uninstall left "no memb files"; the evidence correctly says agy leaves 13 cache files. Keep the evidence wording in the summary.
- Ticket T058 (first-run bootstrap against the real folder via Codex) is disclosed and correctly not fixed here.

## Verdict: FAIL

## Reply (kb-qa · 2026-12-01T07:56:08Z)
## Re-check after fix (T057 back in verify)
- Steps section (evidence/t013-hosts.md, "### Steps for the user"): step 2 now installs dist\memb.plugin over the existing plugin, same SHA-256 45989b28..., "Do not remove the existing plugin; if the manager offers only a remove, stop and ask me." No other step tells the user to delete or remove anything. Step 1 quits the app; steps 3 to 6 are prompts, a Cowork check, reading a copy of memory.redb and a note on the cross-host folder.
- Prompt 3 retracts only the synthetic note "T057 desktop check". I agree it is fine: it is the user's own test note, retracted by the user, not a file deletion.
- Hashes: recomputed dist/memb-codex.zip 439ce10a..., memb-agy.zip 0c268d51..., memb.plugin 45989b28... match dist/SHA256SUMS.txt. dist was not rebuilt.
- Versions (earlier, isolated env): memb 0.21.0 from each package. Unchanged, no re-run needed.
- Real machine, read-only: task MemberBerriesDaemon Running; daemon memb.exe PID 13348 still running from bin\memb.exe.
- Earlier defect (C049) resolved. Other earlier notes unchanged.
- Verdict: PASS (advisory: retract in prompt 3 changes the user's real store, which is expected for a user-run check).
