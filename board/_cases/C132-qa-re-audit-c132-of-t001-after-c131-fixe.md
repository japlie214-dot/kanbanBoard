---
id: C132
title: QA re-audit C132 of T001 after C131 fixes
kind: qa
author: kb-qa
created_at: "2026-12-08T03:37:54Z"
updated_at: "2026-12-08T03:37:54Z"
tickets:
  - "skilldeck/mcp-discovery/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-discovery"
ticket_titles_json: "{\"skilldeck/mcp-discovery/T001\": \"Discover standalone MCP servers across runtimes (API, CLI, workbench section)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T03:37:54Z)
## Verdict: FAIL (P1 regression, one narrow fix)

### Ponytail Diff
- `is_secret_flag` (crates/skilldeck-sync/src/mcp.rs:497-507) now tests the raw word and the de-pluralised word against EXACT and the suffix set. This is a superset of the C130 check, so no leak regresses. Probed: `--pass`, `DB_PASS`, `--credentials` match; `--api-keys`, `--access-tokens`, `--secrets` match; `--keyboards`, `--ports`, `--authors`, `--paths` do not. C131 P1 closed.
- `redact_url` (mcp.rs:597-623) IPv6 change: `http://[::1]/a@b` kept and `http://u:p@[::1]:8080/x` becomes `http://[::1]:8080/x`. Both correct.
- Regression introduced by the IPv6 exemption at mcp.rs:610-613. The exemption is `!after.contains(']')` on the text after the last `:` of the authority. A broken unencoded password that contains `]` now skips the fallback and leaks in full.

### Testing Ladder
- unit: `cargo test --workspace` green (0 failed across all crates; skilldeck-sync 30 passed incl. redaction_closes_qa_c130_findings and the C129 witnesses).
- integration/component: `npm --prefix web run typecheck` exit 0; `npm --prefix web run build` green.
- e2e: `cargo run -q -p skilldeck-cli -- --json mcp list` returns 10 registrations; browser-use present for claude-desktop and antigravity-cli.
- n/a: a live daemon run was not needed for this re-audit.

### Positive + Pluto Witness
- Positive: `http://[::1]/a@b` and `http://u:p@[::1]:8080/x` pass.
- Negative (fails, new leak): `http://u:p]/ss@host` is emitted verbatim as `http://u:p]/ss@host` (full password `p]/ss` plus user `u` exposed). It was stripped to `http://host` before the IPv6 change.
- Witness-safe fix (verified by a mirror of the logic against all witnesses): only exempt the authority when it begins with `[`, i.e. `let broken_password = !authority.starts_with('[') && authority.rsplit_once(':').is_some_and(|(_, after)| !after.is_empty() && !after.chars().all(|c| c.is_ascii_digit()));`. Expected results: `http://[::1]/a@b` kept, `http://u:p@[::1]:8080/x` stripped, `http://u:p]/ss@host` gives `http://host`, `https://host:8080/npm/@scope/pkg` kept.
- Add `redact_url("http://u:p]/ss@host") == "http://host"` to redaction_closes_qa_c130_findings.

### Advisory Notes
- Accepted known limits from C131 (partial fragments, all-digit password with `/`, colon-less userinfo, scheme-less user:pass@host, Session-Id) not reopened.

### Verdict: FAIL
Builder: apply the bracket-start guard above, add the witness, rerun `cargo test --workspace` and the mcp list proof, then resubmit.
