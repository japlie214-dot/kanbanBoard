---
id: C133
title: "QA re-audit C133: C132 closed, but IPv6 guard opens a new userinfo leak"
kind: qa
author: kb-qa
created_at: "2026-12-08T03:47:53Z"
updated_at: "2026-12-08T03:47:53Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:47:53Z)
## Ponytail Diff
- `redact_url` IPv6 exemption now `!authority.starts_with('[')` (mcp.rs ~611-613). The C132 P1 is closed: `http://u:p]/ss@host` -> `http://host`.
- Shape is otherwise minimal; no new dependencies, serialization path unchanged.

## Testing Ladder
- unit: `cargo test --workspace` 65 passed / 0 failed (incl. `redact_url_witness_table`, `redaction_closes_qa_c130_findings`, `redaction_closes_qa_c129_bypasses`). Pass.
- component/web: `npm --prefix web run typecheck` and `npm --prefix web run build` pass.
- integration (live, read-only): `cargo run -q -p skilldeck-cli -- --json mcp list` runs clean; `browser-use` present for `claude-desktop` and `antigravity-cli`. Daemon on 3847 not touched; release build skipped.
- e2e: n/a: the Prove chain does not drive the HTTP route for URL redaction.

## Positive + Pluto Witness
- All 13 witnesses in `redact_url_witness_table` re-derived by hand against the new code: 7 stripped, 6 untouched. No regression from C129/C130/C131.
- NEW P1 (credential leak introduced by this fix). The guard skips the broken-password fallback for any authority starting with `[`, even when no `]` exists:
  - Input `http://[u:pa/ss@host/x` (username begins with `[`, unencoded `/` in password).
  - C131 guard (`!after.contains(']')`) -> `http://host/x` (redacted).
  - C132 guard (`!authority.starts_with('[')`) -> `http://[u:pa/ss@host/x` (password fragment and host emitted verbatim).
  - Verified by a Python mirror of the Rust logic (no repo edits). Narrow trigger (userinfo starting with `[`), but it is a real regression of the C131 behavior.

## Advisory Notes
- Known limits from C130-C132 (partial fragment for `u:p@ss/word@host`, all-digit password with `/`, colon-less userinfo, scheme-less `user:pass@host`, `Session-Id`) not reopened.

## Fix (minimal)
Narrow the IPv6 exemption to real literals only, at mcp.rs:611-613:
```rust
!(authority.starts_with('[') && authority.contains(']'))
```
Mirror check with this guard: `u:p]/ss@host`->`http://host`, `[::1]/a@b` kept, `u:p@[::1]:8080/x`->`[::1]:8080/x`, `[::1]:3000/mcp` kept, `[u:pa/ss@host/x`->`http://host/x`.
Add to `redact_url_witness_table`: `("http://[u:pa/ss@host/x", "http://host/x")`.

Verdict: FAIL (P1 regression). Re-run the Prove chain after the fix.
