---
id: C131
title: "QA re-audit C131: T001 (C130 closure) FAIL, P1 regression in is_secret_flag"
kind: qa
author: kb-qa
created_at: "2026-12-08T03:27:19Z"
updated_at: "2026-12-08T03:27:19Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:27:19Z)
## Ponytail Diff
- Raw diff of `crates/skilldeck-sync/src/mcp.rs` read directly (`is_secret_flag` ~L458-505, `redact_single_arg` ~L540, `redact_url` ~L594-619).
- Plural handling in `is_secret_flag` (L497-504): `let w = w.strip_suffix('s')...unwrap_or(w)` REPLACES the word before the `EXACT` lookup. Any `EXACT` entry that ends in `s` is now unmatchable in its exact form. `pass` is the only such entry (`credentials` still matches via `credential`). The C130 change introduced this.
- redact_url userinfo fix (L599-614) is the intended RFC 3986 authority scope and is sound for the requested cases.

## Testing Ladder
- unit: `cargo test --workspace` green (all suites ok, 0 failed). `redaction_closes_qa_c130_findings` and `redaction_closes_qa_c129_bypasses` pass.
- integration: `cargo run -q -p skilldeck-cli -- --json mcp list` exit 0; browser-use present for claude-desktop and antigravity-cli.
- component: `npm --prefix web run typecheck` and `npm --prefix web run build` exit 0.
- e2e: n/a: certification relies on the CLI JSON output above; the daemon on port 3847 was not touched.

## Positive + Pluto Witness
- Positive: `--api-keys`, `--access-tokens`, `--secrets` redact; `--keyboards`, `--ports`, `--authors`, `--paths` kept; `https://host:8080/npm/@scope/pkg` and `http://127.0.0.1:8080/a@b` preserved; `https://u:pa/ss@host/x` gives `https://host/x`.
- Negative witness (FAIL): probing `is_secret_flag` on the current code gives `--pass` -> false and `DB_PASS` -> false, while `--auth` -> true and `--api-keys` -> true. A value after `--pass` therefore passes through `redact_args` unredacted. This is a secret-flag value leak (P1). It is not covered by any test.
- Witness (P2, same fallback class as the C130 advisories): `https://u:1234/ss@host/x` is kept as-is (all-digit password containing `/`, which parses as host:port per RFC). Accepted as a known limit.
- Witness (P2, over-redaction, display only): `http://[::1]/a@b` -> `http://b` (the `rsplit_once(':')` broken-password check fires on an IPv6 literal with no port). No secret leak; the displayed URL is wrong.

## Advisory Notes
- P2: `https://u:p@ss/word@host/x` -> `https://ss/word@host/x` (unencoded `@` and `/` in password, invalid per RFC 3986). Partial password fragment remains. Known limit, acceptable for a read-only local display.
- P2: IPv6 literal without port false-redaction (see above).
- Accepted per the builder's known limits: colon-less userinfo containing `/`, scheme-less `user:pass@host`, and `Session-Id` headers. None is a P1 for this read-only display.

## Verdict: FAIL
Minimal fix (P1): in `is_secret_flag`, test the raw word and the de-pluralised word, e.g.
`EXACT.contains(&w.as_str()) || EXACT.contains(&w.strip_suffix('s').filter(|s| s.len() >= 3).unwrap_or(w)) || [...].iter().any(|s| w.ends_with(s))`
Add witnesses `--pass`, `DB_PASS` (env-style `DB_PASS=x`), and `redact_args(["--pass","hunter2"])` -> `["--pass", "<redacted>"]` to `redaction_closes_qa_c130_findings`. Optionally guard the `broken_password` branch against IPv6 `[...]` hosts (P2).
