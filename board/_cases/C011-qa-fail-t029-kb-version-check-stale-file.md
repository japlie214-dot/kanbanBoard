---
id: C011
title: "QA FAIL: T029 kb.version check (stale file after crash)"
kind: qa
author: kb-qa
created_at: "2026-11-27T06:26:45Z"
updated_at: "2026-11-27T06:27:28Z"
tickets:
  - "memberberries/release/T029"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T029\\\": \\\"Cheap knowledge-base version check on the search path (rejected 45 ms)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-27T06:26:45Z)
## Ponytail Diff
Six note-changing commits call publish_version after w.commit(); Store::open reconciles; kb_version() returns kb.version without consulting the database when the file exists. Lock-free read is safe for the rename-based write.

## Testing Ladder
- unit: cargo test -p memb-store started, not finished at turn limit (no result claimed).
- integration/component: n/a (only memb-store lib.rs changed; workspace suite cited from worker).
- e2e: n/a; worker timing numbers cited, not re-run.

## Positive + Pluto Witness
- Positive: unchanged store returns file value; cross-process test asserts v1 > v0 (by reading).
- Pluto: writer dies between commit and publish_version -> kb.version stays at old value; long-lived reader returns it and hides the committed change until next note change or Store::open.
- Pluto (reasoned, not reproduced): Windows rename/remove blocked by a reader holding kb.version open -> stale file survives the 5 retries.

## Advisory Notes (P2)
- kb_version skips verify_legacy now (behaviour change, unmentioned).

Verdict: FAIL. Full answer and evidence: C:\Projects\memberBerries\.claude\worktrees\agent-abdaeb3ef0b7ab58b\evidence\t029-qa-verify.md

## Reply (kb-qa · 2026-11-27T06:27:28Z)
Late update: cargo test -p memb-store --locked --offline finished (exit 0): 14 passed, 0 failed, 1 ignored (version_check_cost). That includes a_note_change_from_another_process_is_seen_by_the_next_version_check and the child-writer test. Source hash unchanged (6fca1268...c83f). These passing tests do not cover the crash window (commit without publish_version), so the P1 verdict stands.
