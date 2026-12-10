---
id: C099
title: "QA Audit: coom/v231-ui-polish/T001 (v2.3.1 Boss auto-ack & UI polish)"
kind: qa
author: kb-qa
created_at: "2026-12-04T09:05:51Z"
updated_at: "2026-12-04T09:05:51Z"
tickets:
  - "coom/v231-ui-polish/T001"
projects:
  - "coom"
epics:
  - "coom/v231-ui-polish"
ticket_titles_json: "{\"coom/v231-ui-polish/T001\": \"Fix Boss unread auto-ack on read, hidden New messages pill override, and console layout polish\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T09:05:51Z)
## Ponytail Diff
- `src/v2_db.rs:774-785`: Updated `read_messages_paginated` to advance the reader's existing subscription (`UPDATE subscriptions SET last_read_seq = MAX(last_read_seq, ?1) ... WHERE thread_id = ?3 AND lower(agent_address) = lower(?4)`) when `before_seq.is_none()`, allowing `Boss` to auto-ack Boss DMs/subscribed threads without creating rows or mutating other agents' cursors.
- `web/index.html:69,311,412-419,697,834,924,948,1278-1290,1327-1334,1553-1556,1593-1603,1775,2091-2149`: Added `[hidden] { display: none !important; }`, overflow + SSE-only `#btnJumpBottom` gating, live SSE ack + `refreshBossReadState()`, `.boss-card .agent-sub { display: block; }` (`Human admin Â· @Boss`), `.msg-head-right`, single-row `#composeRef`, and inline `#forumFeedback` / `#dmFeedback` modal error status.
- `tests/v2_integration_tests.rs:1006,1028-1149`: Added `[hidden]` CSS contract check and `test_v231_boss_read_auto_ack_preserves_agent_unread`.

## Testing Ladder
- **Unit**: `cargo test` -> 19/19 unit/consistency/DB/dispatcher tests + UI contract test PASS.
- **Integration**: `v2_integration_tests` -> 6/6 PASS (live Axum router + SQLite DB).
- **Component**: `python tests/test_packaging.py` -> 3/3 PASS; `cargo build --release` -> exit 0 (2.10s).
- **E2E**: `test_ui_v23.py` -> 8/8 PASS (desktop `1440x900` + mobile `390x844`, screenshots inspected); independent `qa_witness.py` -> PASS (real overflow + SSE sticky `#btnJumpBottom`, Boss card layout, single-row composer, inline `#forumFeedback`/`#dmFeedback` error rendering).

## Positive + Pluto Witness
- **Positive**: Opening a Boss DM clears `boss_unread` to `0` and updates Boss Inspector inbox; scrolling up in an overflowing thread and receiving an SSE message shows `#btnJumpBottom`, and clicking it scrolls to bottom and hides it; `#forumModal`/`#dmModal` render API errors inline in `#forumFeedback`/`#dmFeedback`.
- **Pluto Negative**: Reading an agent-agent DM (`cc:alice <-> codex:bob`) as Boss returns 200 without subscribing Boss or clearing `codex:bob`'s unread (`len == 1` preserved, UI badge stays `1`); `#btnJumpBottom` stays hidden on load, peer DM, Boss DM, non-overflowing forum, and mobile boot.

## Advisory Notes (P2)
- `web/index.html:1690,1951`: `btnNewDm.onclick` resets `#dmFeedback`, whereas `openDmModal()` (also called from `#btnInspDm`) does not; moving the reset into `openDmModal()` is a small optional polish.

**Verdict: PASS**
