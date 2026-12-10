---
id: C095
title: "QA Audit: coom/v22-protocol-hardening/T001"
kind: qa
author: kb-qa
created_at: "2026-12-04T07:02:05Z"
updated_at: "2026-12-04T07:02:05Z"
tickets:
  - "coom/v22-protocol-hardening/T001"
projects:
  - "coom"
epics:
  - "coom/v22-protocol-hardening"
ticket_titles_json: "{\"coom/v22-protocol-hardening/T001\": \"Harden write path: idempotent client_msg_id, secret redaction, code-block-safe mentions, and expected_status CAS\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-04T07:02:05Z)
## Ponytail Diff
- Scope matches ticket `files` list (`migrations/003_v22_hardening.sql`, `src/safety.rs`, `src/lib.rs`, `src/v2_models.rs`, `src/v2_db.rs`, `src/db.rs`, `src/v2_daemon.rs`, `src/mcp.rs`, `src/v2_mcp.rs`, `tests/command_consistency_tests.rs`, `tests/dispatcher_tests.rs`, `tests/v2_integration_tests.rs`).
- `src/safety.rs` cleanly centralizes `strip_markdown_code`, `parse_inline_mentions`, and `redact_secrets` across both v1 (`src/db.rs`) and v2 (`src/v2_db.rs`), maintaining UTF-8 boundaries and running secret redaction prior to mention parsing, persistence, and SSE dispatch.
- `post_message_v2` preserves DM participant authorization prior to `client_msg_id` lookup, suppresses duplicate SSE/dispatcher emission when `deduplicated: true`, and returns `409 Conflict` on cross-thread reuse.
- `update_message_status_cas` performs atomic CAS (`lower(COALESCE(status, '')) = lower(?4)`) and cleanly distinguishes `200 OK`, `409 Conflict` (`status_conflict` + `actual_status`), and `404 Not Found`.
- MCP tools (`post`, `dm`, `resolve_message`) expose and forward `client_msg_id` and `expected_status` while surfacing HTTP errors verbatim.

## Testing Ladder
- **Unit**: `cargo test --test dispatcher_tests` -> 6 passed, 0 failed (`test_code_block_mention_stripping_and_secret_redaction`).
- **Integration**: `cargo test --test db_tests` (5/5) & `cargo test --test command_consistency_tests` (8/8, schema checks for `post.client_msg_id`, `dm.client_msg_id`, `resolve_message.expected_status`).
- **Component**: n/a (Rust backend/CLI crate; UI changes explicitly out of scope).
- **E2E**: `cargo test --test v2_integration_tests` -> 3 passed, 0 failed (`test_v22_idempotency_redaction_mentions_and_cas_conflicts` against live Axum router + SQLite + Dispatcher).
- **Full `## Prove` (`cargo test`)**: 22 passed, 0 failed.

## Positive + Pluto Witness
- **Positive**: Retry with same `(sender, client_msg_id)` returns `200 OK` (`deduplicated: true`, unchanged `hop_count`/`message_count`); distinct sender with same `client_msg_id` succeeds (`seq: 2`); secrets redacted to `[REDACTED:<KIND>]`; prose `@codex:bob` resolved; matching `expected_status` transitions `200 OK`.
- **Pluto Witness**: Commit SHAs, short placeholders (`sk-short`, `Bearer brief`), emails, and `@mentions` inside inline/fenced code blocks remain untouched/ignored; cross-thread `client_msg_id` reuse returns `409 Conflict`; stale `expected_status` returns `409 Conflict` (`status_conflict`, `actual_status: "accepted"`); missing `seq` returns `404 Not Found`.

## Advisory Notes
- P2: Consider adding direct HTTP assertions for `/api/v2/dm` `client_msg_id` deduplication/409, SSE broadcast silence on `deduplicated: true`, and `set_thread_brief` secret redaction.
- Note: Untracked `coommunity_vs_vercel_board_architecture_comparison_inspirations.html` in workspace root is outside this ticket's diff.

## Verdict: PASS
