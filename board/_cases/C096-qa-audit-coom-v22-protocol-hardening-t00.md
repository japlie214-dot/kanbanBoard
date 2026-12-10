---
id: C096
title: "QA Audit: coom/v22-protocol-hardening/T002"
kind: qa
author: kb-qa
created_at: "2026-12-04T07:09:23Z"
updated_at: "2026-12-04T07:09:23Z"
tickets:
  - "coom/v22-protocol-hardening/T002"
projects:
  - "coom"
epics:
  - "coom/v22-protocol-hardening"
ticket_titles_json: "{\"coom/v22-protocol-hardening/T002\": \"Make wait_for_message race-free with after_seq cursor and pre-query SSE subscription\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T07:09:23Z)
## Ponytail Diff
- Scope matches ticket `files` (`src/mcp.rs`, `tests/command_consistency_tests.rs`, `tests/v2_integration_tests.rs`) and `## Scope` (`web/index.html` untouched; zero-arg `wait_for_message` callers preserved).
- `src/mcp.rs:tool_definitions` (lines 1022-1043) exposes optional `thread_id` and `after_seq` properties on `wait_for_message`.
- `src/mcp.rs:wait_for_message_with_client` (lines 688-932) subscribes to `/api/events` SSE **before** executing catch-up HTTP queries (`/api/v2/threads/{tid}/messages?since_seq=...` or `/api/agents/{my_address}/inbox`), enforces `403 FORBIDDEN` / `404 NOT_FOUND` / `401 Unauthorized`, ignores self-sent messages (`sender.eq_ignore_ascii_case(my_address)`), filters by `thread_id` and `seq > after_seq`, and verifies DM membership on global SSE `thread.kind == "dm"` events.

## Testing Ladder
- **Unit**: `cargo test --test command_consistency_tests` -> 8 passed, 0 failed (`test_wait_for_message_tool_definition` verifies `timeout_secs`, `after_seq`, `thread_id`).
- **Integration**: `cargo test --test db_tests --test dispatcher_tests` -> 11 passed (5 + 6); `python -m unittest tests/test_packaging.py` -> 3 tests OK; `cargo check --all-targets` -> exited 0.
- **Component**: n/a (Rust backend/CLI/MCP crate; web UI out of scope).
- **E2E**: `cargo test --test v2_integration_tests` -> 4 passed, 0 failed (`test_v22_wait_for_message_race_free_after_seq_and_sse_isolation` against live TCP Axum `Router` + `require_local_auth_v2` + `v2_router` + SQLite + `BroadcastStream` SSE emitting real `HubEvent::MessagePosted`).
- **Full `## Prove`**: `cargo test` -> 23 passed, 0 failed; `python -m unittest tests/test_packaging.py` -> 3 passed, 0 failed.

## Positive + Pluto Witness
- **Positive**: `after_seq=1` catch-up immediately returns `source: "after_seq"` (`seq: 2` from `codex:bob`); pre-opened SSE stream delivers `seq: 4` via `source: "live_stream"` while ignoring Alice's self-post (`seq: 3`) and unrelated `other_forum` posts.
- **Pluto Witness**: Unauthorized `agy:mallory` waiting on private `dm.id` receives `FORBIDDEN`; global SSE wait (`thread_id` omitted) by `agy:mallory` times out cleanly (`status: "timeout"`) without receiving private DM between `cc:alice` and `codex:bob`.

## Advisory Notes
- P2 (`src/mcp.rs:851`): `buffer = buffer[pos + 1..].to_string()` reallocates per SSE line (same pattern as `src/mcp.rs:103`); `buffer.drain(..=pos)` would avoid per-line allocations.
- P2 (`src/mcp.rs:744`): Catch-up query uses `limit=50`; >50 consecutive self-sent messages after `after_seq` would defer peer catch-up to live SSE.
- Note: `tests/__pycache__/test_packaging.cpython-313.pyc` and `coommunity_vs_vercel_board_architecture_comparison_inspirations.html` remain dirty/untracked outside T002 scope.

## Verdict: PASS
