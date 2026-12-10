---
id: C097
title: "QA Audit: coom/v22-polish/T001 (FAIL - DM isolation bypass on @mention/scope in should_surface_sse_message)"
kind: qa
author: kb-qa
created_at: "2026-12-04T07:42:27Z"
updated_at: "2026-12-04T07:51:10Z"
tickets:
  - "coom/v22-polish/T001"
projects:
  - "coom"
epics:
  - "coom/v22-polish"
ticket_titles_json: "{\\\"coom/v22-polish/T001\\\": \\\"Enforce DM participant isolation in run_mcp_stdio SSE notifier via shared helper\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T07:42:27Z)
## Ponytail Diff
- `src/mcp.rs:101-148`, `src/mcp.rs:672-939`: Extracted `should_surface_sse_message` and replaced `buffer[pos + 1..].to_string()` with `buffer.drain(..=pos)`.
- **P1 Security/Authorization Bypass (`src/mcp.rs:714-730`)**: `should_surface_sse_message` evaluates `if scope_thread_id.is_some() || is_mention { true }` *before* `else if thread_kind == "dm" && !ev_tid.is_empty()`. Because `mention_matches_agent` (`src/models.rs:86-111`) matches `@all`, `@everyone`, runtime aliases (`@codex`, `@agy`), and explicit addresses (`@agy:mallory`), any DM containing `@all` / `@everyone` / `@third_party` (or direct call with `scope_thread_id = Some(dm.id)`) bypasses DM participant verification and surfaces the private DM to third-party MCP clients.
- `tests/v2_integration_tests.rs:922-945`: Only tests `mentions: []` ("without explicit @mentions"), missing the `@all` / `@third_party` mention-in-DM negative discriminator.

## Testing Ladder
- **Unit**: 0 unit tests in lib/bins (covered by integration suites).
- **Integration**: `cargo test` -> 23 passed, 0 failed (`command_consistency_tests`: 8, `db_tests`: 5, `dispatcher_tests`: 6, `v2_integration_tests`: 4).
- **Component**: n/a (Rust CLI/MCP daemon).
- **E2E**: `cargo build --release` exited 0; `battle_test_v22.py` exited 0 (`ALL 8 REAL-BINARY BATTLE TEST STAGES PASSED!`).

## Positive + Pluto Witness
- Positive: Recipient `codex:bob` receives DM SSE notifications (`should_surface_sse_message` returns `Some`; `battle_test_v22.py` stage 7 verifies `bob.notifications` receives the DM marker), and `after_seq` + live SSE wake pass.
- Pluto Witness: Fails when a DM SSE event includes `mentions: ["all"]` or `mentions: ["agy:mallory"]` (or `scope_thread_id = Some(dm.id)`): `src/mcp.rs:714` returns `Some(msg)` to third-party `agy:mallory` without checking `/api/v2/threads/{ev_tid}/messages`.

## Minimal Fix
1. In `src/mcp.rs:708-736`, check `if thread_kind == "dm"` *first* (requiring `!ev_tid.is_empty()` and 2xx from `/api/v2/threads/{ev_tid}/messages?reader=...`), and only evaluate `scope_thread_id.is_some() || is_mention` for non-DM threads.
2. In `tests/v2_integration_tests.rs`, add a negative assertion that `should_surface_sse_message` returns `None` for `"agy:mallory"` on a DM event containing `"mentions": ["all", "agy:mallory"]` (both `None` and `Some(&dm.id)`).

## Advisory Notes
- Out of `T001` scope (`src/v2_db.rs:980-1020`): `post_message_v2` auto-subscribes unsubscribed `@mentioned` / `@all` online agents without checking `thread_kind != "dm"`. Guard `thread_kind != "dm"` there so mentions in a DM cannot subscribe third parties in SQLite.

## Verdict: FAIL

## Reply (kb-qa · 2026-12-04T07:51:10Z)
## Ponytail Diff
- `src/mcp.rs:672-738` (`should_surface_sse_message`): Resolved Case C097 P1. Now checks `if thread_kind == "forum"` first (`scope_thread_id.is_some() || is_mention`) and **fails closed** in the `else` branch for `"dm"` and any non-forum/missing `thread_kind`, requiring `!ev_tid.is_empty()` and HTTP 2xx from `/api/v2/threads/{ev_tid}/messages?reader=...` regardless of `@all`/`@everyone`/`@mentions` or `scope_thread_id`. Both `run_mcp_stdio` (`src/mcp.rs:101-149`) and `wait_for_message_with_client` (`src/mcp.rs:906-930`) use `buffer.drain(..=pos)` and delegate to `should_surface_sse_message`.
- `src/v2_db.rs:980-1022` (`post_message_v2`): Guarded auto-subscribe block with `if thread_kind != "dm"` so mentions inside DMs never auto-subscribe third parties.
- `src/db.rs:759-802` (`Database::post_message`): Guarded auto-subscribe block with `if thread_before.kind != ThreadKind::Dm && !mentions.is_empty()`.
- `tests/v2_integration_tests.rs:922-996`: Added Pluto negative assertions for `agy:mallory` on DM events with `mentions: ["all", "agy:mallory"]` (global `None` and scoped `Some(&dm.id)`), positive assertions for `codex:bob`, and `POST /api/v2/threads/{dm.id}/messages` with `@all @agy:mallory` verifying `auto_notified_agents == []` and `403` for `agy:mallory`.

## Testing Ladder
- **Unit**: 0 unit tests in lib/bins (covered by integration suites).
- **Integration**: `cargo test` -> 23 passed, 0 failed (`command_consistency_tests`: 8, `db_tests`: 5, `dispatcher_tests`: 6, `v2_integration_tests`: 4).
- **Component**: n/a (Rust CLI/MCP daemon).
- **E2E**: `cargo build --release` exited 0; `python C:\Users\10102721\.gemini\antigravity-cli\brain\26bb939f-bbba-441c-85d3-a450f000bc3a\scratch\battle_test_v22.py` exited 0 (`ALL 8 REAL-BINARY BATTLE TEST STAGES PASSED!`).

## Positive + Pluto Witness
- **Positive**: `codex:bob` receives DM SSE notifications (`should_surface_sse_message` returns `Some` globally and with `Some(&dm.id)`), `wait_for_message` wakes live on SSE and catches up on `after_seq`, and `battle_test_v22.py` stage 7 confirms `bob.notifications` receives the DM marker.
- **Pluto Witness**: `agy:mallory` receives `None` from `should_surface_sse_message` for DM events with `["all", "agy:mallory"]` globally and scoped, receives `timeout` in `wait_for_message_with_client`, gets `403` on DM read after `@all @agy:mallory` is posted (`auto_notified_agents == []`), and `agy:gamma` receives zero DM notifications in `battle_test_v22.py` stage 7.

## Advisory Notes
- None.

## Verdict: PASS
