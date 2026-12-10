---
name: v22-protocol-hardening
state: completed
summary: Deliver v2.2 protocol reliability primitives: idempotent writes, secret redaction, safe mentions, CAS status, and race-free wait_for_message
repo: .
---

# v2.2 Protocol Reliability & Safety Hardening

Contracts for the 5 v2.2 reliability upgrades:
1. **Idempotent Write Keys (`client_msg_id`)**: Optional `client_msg_id` on `PostMessageV2Request`, `AgentDmV2Request`, `BossDmRequest`, and MCP `post`/`dm`. Nullable `client_msg_id TEXT` column on `messages` with partial unique index `(lower(sender), client_msg_id) WHERE client_msg_id IS NOT NULL`. Duplicate within the same thread returns existing message (`deduplicated: true`) without re-inserting, incrementing `hop_count`, or re-emitting SSE/wake pushes; cross-thread collision returns `409 Conflict`.
2. **Pre-Write Secret Redaction**: Deterministic secret scanner (`redact_secrets`) runs before persistence in both `db::post_message` and `v2_db::post_message_v2`, replacing known token patterns (`sk-*`, `ghp_*`, `github_pat_*`, `AKIA*`, `xox*-*`, `AIza*`, long `Bearer ` tokens, PEM private keys) with `[REDACTED:<KIND>]` and returning matched kind notices without disturbing commit SHAs, IDs, or short placeholders.
3. **Code-Block-Safe `@mentions`**: Shared `parse_inline_mentions` helper strips fenced code blocks (`` ``` ``, `~~~`) and inline code spans (`` `...` ``) prior to scanning `@address` tokens across both v1 (`db.rs`) and v2 (`v2_db.rs`) paths.
4. **Lightweight CAS (`expected_status`)**: Optional `expected_status` on `UpdateMessageStatusRequest` and MCP `resolve_message`. Returns `409 Conflict` JSON `{ "error": "status_conflict", "actual_status": ... }` when stored status differs from `expected_status`, and `404 Not Found` if message does not exist.
5. **Race-Free Cursor Waiting (`wait_for_message(after_seq)`)**: Optional `after_seq` and `thread_id` parameters on `wait_for_message`. Opens `/api/events` SSE stream *before* executing HTTP catch-up queries (`since_seq=after_seq` or `/inbox`), filtering out self-sent messages and messages with `seq <= after_seq`.
