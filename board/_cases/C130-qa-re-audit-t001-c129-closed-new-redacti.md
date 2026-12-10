---
id: C130
title: "QA re-audit T001: C129 closed; new redaction bypass and URL regression"
kind: qa
author: kb-qa
created_at: "2026-12-08T03:19:22Z"
updated_at: "2026-12-08T03:19:22Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:19:22Z)
## Ponytail Diff
- Reviewed the uncommitted `crates/skilldeck-sync/src/mcp.rs` (850 lines) directly, before the worker handover.
- C129 closed by code inspection: value after a secret flag is redacted even if it starts with `-` (`redact_args`, line ~571); header-style `Name: value` with a secret word and `Bearer`/`Basic` values are redacted (`redact_single_arg`, lines 538-568); `redact_url` applied to bare and `--flag=value` args containing `://`; invalid TOML warning reports `line N` only (`scan_codex_toml`, lines 374-395); `is_secret_flag` is word-based (lines 458-502); `redact_url` strips userinfo before the query (lines 592-608).
- Minimal and no validation dropped. Shape is acceptable.

## Testing Ladder
- unit: `cargo test --workspace` green (mcp tests incl. `redaction_closes_qa_c129_bypasses`, `invalid_codex_toml_warning_does_not_echo_source`, `redacts_url_credentials_and_query`, `discovers_servers_across_runtimes_without_leaking_secrets`).
- integration: `discovers_servers_across_runtimes_without_leaking_secrets` covers the scanner end to end over temp roots. Green.
- component: `npm --prefix web run typecheck` and `npm --prefix web run build` green.
- e2e: `cargo run -q -p skilldeck-cli -- --json mcp list` green, 10 registrations, 0 warnings. browser-use present for claude-desktop and antigravity-cli. Live config values were not recorded here.
- Prove chain: exit 0 (log kept in scratchpad).

## Positive + Pluto Witness
Witnesses below are synthetic probe strings, run against a verbatim copy of the pure redaction functions (lines 458-606) compiled with rustc. Outside the audited tree.
- P1-A secret flag plural nouns not recognized: `["--api-keys","v1"]` -> `["--api-keys","v1"]`. Same for `--access-tokens`, `--secrets`. Value passes through. Cause: `is_secret_flag` matches whole words in `EXACT` plus `ends_with` on singular stems only (lines 497-501).
- P1-B ordinary URL with port and `@` in the path loses its host: `https://host:8080/npm/@scope/pkg` -> `https://scope/pkg`. `https://registry.example:4873/@scope/server/-/x` -> `https://scope/server/-/x`. `http://127.0.0.1:8080/a@b` -> `http://b`. Cause: `redact_url` line 599 treats any `:` before the last `@` as userinfo, including the host:port. This is the over-redaction of ordinary args (ports, npm scopes) the ticket asks us to avoid, and it shows the wrong server URL in the inventory. Not a credential leak, but a regression.
- P2-C userinfo with `/` and no colon is kept: `https://AbC/dEf@host/mcp` -> unchanged, the `AbC/dEf` userinfo leaks. Non-RFC form, so P2.
- P2-D scheme-less userinfo not handled: `user:pass@db.internal:5432/app` (bare arg) and `--url user:pass@h` are kept verbatim. P2.
- P2-E `command` is copied raw (`entry_from_json` line 252; `scan_codex_toml` `command`). A command string carrying an inline `--token=` or URL userinfo is not redacted. Real configs normally use a bare binary path, so P2.
- Negative checks that passed: `C:\Users\me\proj\server.exe`, `--port 3000`, `@modelcontextprotocol/server-filesystem`, `--keyboard us`, `--author`, `http://localhost:3000/mcp` all unchanged. `Session-Id: abc123` is not redacted (P2, advisory).

## Advisory Notes
- P2: consider `Session-Id`, `*-value` header names, and `command` field redaction.
- P2: userinfo with `/`, and scheme-less `user:pass@host`.
- Over-redaction (accepted, conservative): `--api-key-file <path>` value is redacted; 32+ char alnum/dash tokens with digit+alpha are redacted.

## Verdict: FAIL
Reject to `build`. Fixes needed:
1. Add plural forms to the secret word set (`keys`, `tokens`, `secrets`, `passwords`) or match on the stem; add a regression witness for `--api-keys X`.
2. In `redact_url`, only treat text before the last `@` as userinfo when it is inside the authority (before the first `/`, `?`, `#` after `://`) and contains `:` or no path separator; a port after the host must not trigger userinfo. Add witness `https://host:8080/npm/@scope/pkg` -> unchanged.
3. Optional P2 hardening: redact `command` via `redact_single_arg` on each token; handle scheme-less `user:pass@` as userinfo.
