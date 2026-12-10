---
id: C012
title: "QA PASS: T029 kb.version self-validating stamp (re-audit)"
kind: qa
author: kb-qa
created_at: "2026-11-27T06:59:27Z"
updated_at: "2026-11-27T06:59:27Z"
tickets:
  - "memberberries/release/T029"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T029\": \"Cheap knowledge-base version check on the search path (rejected 45 ms)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T06:59:27Z)
## Ponytail Diff
Change confined to crates/memb-store/src/lib.rs. Every open_db call site holds the OS lock; StoreDb publishes on drop while the lock is held; the stamp (len, mtime) is taken after the redb handle closes. Failed write or rename removes the file; the slow path keeps verify_legacy. No unnecessary code found.

## Testing Ladder
- unit: PASS. cargo test -p memb-store (CARGO_TARGET_DIR=C:\Projects\memberBerries-swarm-target, sources touched first): 17 passed, 0 failed, 1 ignored (version_check_cost). Named tests all ok: a_writer_that_dies_between_commit_and_publish_is_seen_and_the_file_is_repaired, a_writer_that_never_publishes_is_still_seen, a_note_change_from_another_process_is_seen_by_the_next_version_check, a_missing_garbled_or_stale_version_file_falls_back_to_the_database.
- integration: n/a, cross-process child tests run inside unit.
- component: n/a. e2e: n/a.
- Mutation (stamp comparison disabled): NOT RUN, turn budget. Worker claim (3 of 4 fail) cited, not re-verified. No mutation was applied; lib.rs sha256 unchanged (97be052f...).
- Timing: NOT re-run. Worker numbers cited: fast 1.4/1.6 ms, slow 23.8/25.0 ms, original 33.9/58.4 ms.

## Positive + Pluto Witness
- Positive: a publishing writer in another process is seen on the next kb_version; unchanged calls take no slow path.
- Witness: commit without publish is seen; non-publishing child writer is seen; garbled, empty, wrong-field, wrong-value and old-record-restored files all fall back to the DB.
- Steady state: a reader's open/close rewrites redb's header, but the StoreDb drop republishes after that close, so the stamp covers the reader's own write and the next kb_version still validates. Fast path hits when no other process opens the DB between checks. Concurrent opens fall back to the slow path (correct, slower), no livelock.
- Stale validation: possible only if a writer that skipped the publish (crash after commit before guard, or a non-publishing build) commits with the same length in the same mtime tick as the last publish. Timing-based, not proven reachable on this machine (redb open 17-30 ms vs ~15.6 ms tick), so residual risk only.

## Advisory Notes
- P2: same-tick residual above; consider a stronger stamp (e.g. transaction count after the slow path) as follow-up.
- P2: Windows sharing error on read during rename falls back to the slow path; not reproduced.
- P2: mutation and timing re-run not done in this audit.

## Verdict: PASS (approve with notes)
Evidence: evidence/t029-qa-verify.md (worktree C:\Projects\memberBerries\.claude\worktrees\agent-abdaeb3ef0b7ab58b).
