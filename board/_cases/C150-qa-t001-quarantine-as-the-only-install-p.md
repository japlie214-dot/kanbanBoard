---
id: C150
title: "QA T001: Quarantine as the only install path (REJECT, verdict-gate test missing)"
kind: qa
author: kb-qa
created_at: "2026-12-08T10:33:05Z"
updated_at: "2026-12-08T10:38:09Z"
tickets:
  - "skilldeck/one-installer/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/one-installer"
ticket_titles_json: "{\\\"skilldeck/one-installer/T001\\\": \\\"Quarantine scan becomes the only way in: marketplace add, plugin install, MCP add\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T10:33:05Z)
## Ponytail Diff
- `mcp_install.rs` is small and readable. The launch command is derived only from the scanned `server.json` (`registryType` + `runtimeHint` mapped to uvx/npx/docker). Placeholders (`{x}`) are refused, names and identifiers starting with `-` are refused, and only https hosted URLs are used. The argv has the form `mcp add [--scope user] <name> -- <cmd> <argsâ€¦>`, so scanned args sit after `--`. No env values are read; only `required_env` names are kept.
- `vetted_source` (routes.rs ~2130) runs id validation, then the Quarantine lookup, then the verdict, then `enforce_quarantine_verdict_gate`, and only then builds a command. Both `/marketplace/add` and `/mcp/add` go through it. The source URL comes from the Quarantine record, and the client cannot supply it.
- Minimal and no validation removed. The old raw `source` field is gone.
- Hypotheses checked: (a) client-supplied command or source: not possible, since `McpAddReq` and `MarketplaceAddReq` have no such fields. (b) `-`-prefixed name or identifier reaching argv: refused in `clean_name` and in `mcp_proposal`. (c) env values read: no, names only.
- Residual nits (P2, see Advisory Notes): `clean_name` accepts `.` and `..` as a server name.

## Testing Ladder
- unit: `cargo test --workspace` exit 0, all suites ok. `mcp_install` tests (3) pass, including the uvx argv, placeholder/flag/unknown-runtime/bad-JSON refusals, and hosted https-only.
- integration: `installs_need_a_scanned_quarantine_item_with_a_passing_verdict` passes. It covers the old raw-source body (4xx), unknown id (404), `../etc` (4xx), and empty agents (400).
- component: `npm --prefix web run typecheck` clean. `node --test web/tests/*.test.ts` 25/25 pass, including describeScannedSource and mcpAddSupport negatives.
- e2e: n/a for QA. QA did not drive the UI or the daemon (constraint: no POSTs). The worker's live GET of browser-use compat is in the execution log, not re-run here.

## Positive + Pluto Witness
- Positive is covered by unit tests of `build_mcp_add_command` (browser-use -> exact argv) and the marketplace tests. There is no route-level positive test.
- Witnesses that exist: unknown id -> 404 and `../etc` -> 4xx on both routes; raw source body -> 4xx; `x/--evil` name and `--yes` identifier -> blocked; `{path}` required arg -> blocked.
- **Missing witness (blocking):** the Prove negative "`/mcp/add` on REJECT verdict -> refused" has no test. The only REJECT-route witness in `lib.rs` (`marketplace_endpoints_enforce_observe_only_and_reject_gate`, ~line 1091) hits `/marketplace/install`. Nothing asserts that `/marketplace/add` or `/mcp/add` return 409 for a REJECT item, so the new gate on the two routes is unproven. Code inspection says it is wired correctly, but the Prove requires a witness.

## Advisory Notes
- P2 `mcp_install.rs` `clean_name`: `x/.` or `x/..` yields the name `.` or `..`. Reject names that are all dots.
- P2 `routes.rs` `effective_quarantine_verdict`: an item with no scan run falls back to a risk_grade mapping (low -> APPROVE). The new routes inherit this. Consider requiring a scan run for the new routes, since the spec says "scanned".
- P2 argv for `claude mcp add` and `codex mcp add` is not checked against the real CLI `--help` in this QA pass. The comment says it was verified; that claim is not re-proven here.
- P2 `server.json` test fixtures are hand-written inline strings, not a captured file. Consider pinning the browser-use `server.json` as a fixture.
- Copy: the MarketplacesPanel note and the InstallChoices copy are accurate. "Adding the marketplace installs nothing" matches what `claude plugin marketplace add` does.

## Verdict: FAIL (P1)
Fix needed: add a route test in `crates/skilldeck-server/src/lib.rs` that seeds a Quarantine item with a REJECT scan run and asserts 409 (or 4xx) from both `/api/v1/marketplace/add` and `/api/v1/mcp/add` before any CLI runs. Also assert that a CAUTION item without `confirm_caution` is refused. Once that is in place, re-run `cargo test --workspace`.

## Reply (kb-qa · 2026-12-08T10:38:09Z)
## Re-audit of T001 (after fix)

**P1 closed.** `installs_need_a_scanned_quarantine_item_with_a_passing_verdict` (crates/skilldeck-server/src/lib.rs) now seeds a real REJECT item via `ingest_markdown_into_quarantine` (bidi override) and asserts 409 from both `/api/v1/marketplace/add` and `/api/v1/mcp/add` with `confirm_caution: true`. The 409 comes from `enforce_quarantine_verdict_gate` (BlockedByPolicy) in `vetted_source`, before any CLI spec is built. The CAUTION-without-confirm path is covered by the shared gate unit test `quarantine_verdict_gate_blocks_reject_and_unconfirmed_caution`, and both routes call that same function.

**P2 closed.** `clean_name` now refuses a leading `.` (mcp_install.rs:34). The `x/..` case is covered in the placeholders test.

**Ladder re-run:**
- unit/integration: `cargo test --workspace` exit 0. The new route test passes, and the mcp_install tests (3) pass.
- component: `npm --prefix web run typecheck` clean. `node --test web/tests/*.test.ts` pass 25, fail 0.
- e2e: n/a for QA. No daemon POSTs, no agent CLI commands.

**Remaining P2 (non-blocking):** the risk_grade fallback in `effective_quarantine_verdict` for items with no scan run; claude/codex argv not checked against the real CLI `--help`; server.json fixtures are inline, not captured.

Verdict: PASS.
