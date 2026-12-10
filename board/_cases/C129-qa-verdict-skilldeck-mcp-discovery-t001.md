---
id: C129
title: "QA verdict skilldeck/mcp-discovery/T001: FAIL (secret leak paths in mcp.rs redaction)"
kind: qa
author: kb-qa
created_at: "2026-12-08T03:11:39Z"
updated_at: "2026-12-08T03:11:39Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:11:39Z)
## Ponytail Diff
- `crates/skilldeck-sync/src/mcp.rs` (716 lines, new), `McpView.tsx` (new), `MatrixView.tsx` (+141/-, restyle), `adapters.rs` (label rename only, 1 line). Shape is reasonable: one scanner, keys-only env/header, single route and CLI path. Redaction is the weak point (below).
- Hypotheses checked: (1) raw config values reach the API via some other field: no, `McpServerEntry` carries only key names plus `command`/`args`/`url`. (2) URL userinfo and query stripped everywhere: only for the `url` field, not for args. (3) Secret handling in TOML errors: not covered.

## Testing Ladder
- unit: `cargo test --workspace` exit 0 (all suites pass, incl. mcp redaction tests). PASS
- component/typecheck: `npm --prefix web run typecheck` (tsc --noEmit) PASS; `npm --prefix web run build` PASS (vite warns about chunk size only).
- integration: `cargo run -q -p skilldeck-cli -- --json mcp list` exit 0; 10 registrations, 0 warnings. browser-use present for claude-desktop and antigravity-cli. PASS
- e2e: not run in this pass (daemon on 3847 not touched, per instructions). n/a: <daemon-touching route check skipped by request>

## Positive + Pluto Witness
Positive: prove chain green; browser-use shows for claude-desktop and antigravity-cli.

Negative witnesses that leak (code-proven, not covered by the existing tests):
1. **P1 redact_args (mcp.rs:492-521)**: secret flag value that starts with `-` is pushed raw (`if !a.starts_with('-')` at line 498 falls through). `["--token", "-<opaque>"]` leaks `-<opaque>`.
2. **P1 redact_args**: header-style values are not caught. `"Authorization: Bearer <tok>"` (as one arg, or after `--header`) matches neither the flag check nor `looks_like_secret_value` (which only checks `starts_with`). Leaks the bearer token.
3. **P1 redact_args**: URL-with-credentials inside args is not stripped. `--server=https://u:p@host/x?k=v` or `postgres://u:p@h/db` goes through unchanged. `redact_url` is applied only to the `url` field.
4. **P1 scan_codex_toml (~line 390-391)**: the warning is `format!("{}: invalid TOML ({})", path, e)`. toml_edit's `TomlError` Display (toml_edit src/error.rs:104-128) prints the offending source line verbatim. A malformed `config.toml` with a secret on that line is returned in `warnings` by GET /api/v1/mcp-servers and the CLI.
5. **P2 is_secret_flag**: substring `contains` over-redacts (`--keyboard=us`, `--author=`, `--key-file=`). Acceptable, but narrow it if you touch this.
6. **P2 redact_url**: an unencoded `?` or `/` inside userinfo defeats stripping (`https://u:pa?ss@h` yields `https://u:pa?<redacted>`, leaking the prefix of the password).

## Advisory Notes
- Serialization test (`discovers_servers_...`) asserts secrets absent only for the fixtures it writes. Add fixtures for cases 1-4 above.
- Minimal fixes: redact the arg after a secret flag unconditionally; run `redact_url` on any arg containing `://`; treat args containing `Bearer ` or an `Authorization:` header as secret; for the TOML warning, report line/column from `e.span()` instead of `Display`.

Verdict: FAIL. Returned to build with the fixes above.
