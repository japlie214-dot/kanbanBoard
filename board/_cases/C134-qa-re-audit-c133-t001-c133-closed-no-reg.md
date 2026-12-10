---
id: C134
title: "QA re-audit C133 (T001): C133 closed, no regression, PASS"
kind: qa
author: kb-qa
created_at: "2026-12-08T03:55:56Z"
updated_at: "2026-12-08T03:55:56Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:55:56Z)
## Ponytail Diff
- `redact_url` (mcp.rs ~595-654) rewritten to fail closed: `is_plain_authority()` + RFC 3986 userinfo strip + fallback to the first following '@' that yields a plain authority, else whole remainder redacted.
- Shape is compact, no new dependencies, serialization path unchanged. Caller unchanged.

## Testing Ladder
- unit: `cargo test --workspace` all green (skilldeck_sync 31/31 incl. `redact_url_witness_table`, `redaction_closes_qa_c129_bypasses`, `redaction_closes_qa_c130_findings`, `invalid_codex_toml_warning_does_not_echo_source`; core 12/12, lint 9/9, server 8/8, cli 5/5).
- component/web: `npm --prefix web run typecheck` and `npm --prefix web run build` pass.
- integration (live, read-only): `cargo run -q -p skilldeck-cli -- --json mcp list` exit 0, no errors; `browser-use` present under claude-desktop and antigravity-cli. Daemon on 3847 not touched; release build skipped.
- e2e: n/a: Prove chain does not drive the HTTP route for URL redaction.

## Positive + Pluto Witness
- C133 closed: `http://[u:pa/ss@host/x` -> `http://host/x` (standalone probe of the extracted function, plus witness table).
- C129-C132 witnesses: all 15 table cases hold; no regression.
- Additional probes (standalone compile of the same function): `http://u:p]/ss@host` -> `http://host`; `http://u:p]/ss@[bad/x` -> `http://<redacted>`; `https://u:p@ss@host/x` -> `https://host/x`; `http://[::1]:3000/mcp`, `localhost:3000`, `127.0.0.1:8080/a@b`, `my_host-1.corp.local:9000`, npm `@scope` in path, `${PORT}` template: all kept as expected.
- Known limits (not reopened): `u:p@ss/word@host` fragment, all-digit password with '/', colon-less userinfo, scheme-less user:pass@host, Session-Id.

## Advisory Notes (P2, not blocking)
- Same accepted family as the all-digit password limit: `https://u:1234?@host/x` -> `https://u:1234?<redacted>` (the plain-authority check accepts `u:1234`, so the userinfo survives up to '?'). Equivalent to the accepted '/' variant; recommend folding it into the known-limit list.
- Over-redaction (display only, no secret leak): a non-plain authority (non-ASCII host such as an IDN, or a `%25` IPv6 zone id) together with an '@' later in the path is mangled, since the fallback picks the path '@'. E.g. `https://mÃ¼nchen.de/@user/pkg` -> `https://user/pkg`; `http://[fe80::1%25eth0]:8080/@scope/pkg` would likewise lose its host. Rare for MCP endpoints; could be tightened by only falling back when the authority contains ':' or is bracketed.

## Verdict: PASS
