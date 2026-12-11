---
id: C179
title: "T094 QA: scroll_chunk_read refuses a missing chunk (0.45.0)"
kind: qa
author: kb-qa
created_at: "2026-12-10T07:45:30Z"
updated_at: "2026-12-10T07:45:30Z"
tickets:
  - "memberberries/release/T094"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T094\": \"0.45.0: scroll_chunk_read says no such chunk\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T07:45:30Z)
## Ponytail Diff
- `crates/memb/src/main.rs` (scroll_chunk_read, ~L2597) and `crates/memb/src/curator_mcp.rs` (read_chunk, ~L284): one `.ok_or(...)` on the `Option` from `memb_scroll::read_chunk`. Minimal and the same shape in both readers. Gates (`hook_allowed`, `reject_secrets`, paging limits) are untouched.
- Callers checked: `memb_scroll::read_chunk` returns `None` only when the chunk id is absent from `CHUNKS_TABLE` (`crates/memb-scroll/src/lib.rs:955-963`). Offset past the end still returns `Some`, so the new error does not misfire on a real chunk. `viewer.rs:337` and `main.rs:1143` already map `None` to "no such chunk", so the wording is consistent.
- Version 0.45.0 is consistent across `Cargo.toml`, `packages/agy`, `packages/codex`, `packages/cowork`, `packages/desktop`.

## Testing Ladder
- unit: n/a: the change is a one-line `Option`-to-`Result` mapping with no new pure function.
- integration: `cargo test -p memb --locked --test stdio hooks_honor_the_capture_switch_exclusions_and_deduplicate` passes. It drives the real `memb mcp` stdio server.
- component: n/a: the curator and server readers have no separate component seam for this change.
- e2e: `cargo test --workspace --locked --no-fail-fast` (exact `## Prove`) exited 0. Every `test result` line is `ok`, with no FAILED or panicked lines.

## Positive + Pluto Witness
- Negative witness: `scroll_chunk_read` with `chunk_id=chk_cc_session1_0000` against an empty store. The stdio test asserts `is_error` is true. The old `{"chunk":null}` success would fail this assertion, so the regression is caught.
- Positive path: `Some` results are unchanged, since the change only adds an error on `None`.

## Advisory Notes
- `stdio.rs` (assertion after `second = invoke(...)`): the assertion accepts `"no such chunk" || "scroll access is disabled"`. A second, weaker witness could mask a gate change. Prefer pinning the exact new message, or split the two cases. Not a fidelity failure, since the test is a real stdio seam and `is_error` pins the regression.
- The curator branch (`curator_mcp.rs` read_chunk, "no such chunk: the store holds no chunk by that id") has no test. It is only reachable when a chunk belongs to the run but is missing from the store. Consider a test if one is cheap.
- The new assertion sits inside `hooks_honor_the_capture_switch...`, which is an unrelated test name. Optional move to a scroll-read test.

Verdict: PASS (P2 advisories only; no P0/P1 findings).
