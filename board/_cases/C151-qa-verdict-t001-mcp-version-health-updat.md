---
id: C151
title: "QA verdict T001: MCP version/health/update - FAIL (2 P1, 2 P2)"
kind: qa
author: kb-qa
created_at: "2026-12-08T12:36:35Z"
updated_at: "2026-12-08T12:51:17Z"
tickets:
  - "skilldeck/mcp-updates/T001"
projects:
  - "skilldeck"
epics:
  - "skilldeck/mcp-updates"
ticket_titles_json: "{\\\"skilldeck/mcp-updates/T001\\\": \\\"MCP server version, health and update check\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T12:36:35Z)
## Ponytail Diff
- Raw diff read: crates/skilldeck-sync/src/mcp_updates.rs (new, ~1280 lines), routes.rs (GET/POST mcp-servers update routes), server lib.rs test, web capabilities.ts (withMcpStatus, mcpCell), SkillActionMenu.tsx (McpStatusLine), MatrixView.tsx.
- Shape is reasonable: installer is read from disk, command rebuilt from disk in POST, names validated before URL/command, cache keyed per day and per binary stamp.
- Hypotheses checked: (a) only package entry points run - FAILED, see P1-1; (b) probe env clean - holds (env_clear + allowlist, lines 674-688); (c) POST ignores program/package - holds (serde ignores extra fields, command from scan_mcp_servers at routes.rs POST handler); (d) hostile names never reach URL - holds (valid_pypi_name/valid_npm_name at lines 967-973).

## Testing Ladder
- unit: `cargo test --workspace` exit 0 (all suites ok, sync mcp_updates tests included).
- integration: server test mcp_update_runs_only_what_skilldeck_found_on_disk ok (404 for unknown server, guard refuses without x-skilldeck-client header).
- component: `npm --prefix web run typecheck` clean; `node --test tests/*.test.ts` 26/26 pass.
- e2e: builder's isolated-daemon run recorded in execution log; not re-run (no POST against real daemon, per instructions).
- Real-daemon read-only: not re-fetched in this audit; builder's log reports it.

## Positive + Pluto Witness
- Positive: installer detection for pip / uv_tool / npm_global / uvx / npx / script / remote and the pinned-uvx "no update" path are covered by installers_are_read_from_disk_for_every_kind and check_reports_versions_health_and_caches_for_a_day (passes).
- Witness: interpreters (node) and unplaced GUI exe are not probed (test lines 1105-1116 pass).
- Witness that FAILS the guarantee: an unclaimed executable in a tool bin folder is probed (see P1-1).

## Findings
P1-1 (focus area 1, contradicts module doc at mcp_updates.rs:8-9 "programs Skilldeck can't place are never run"):
- detect_installer returns kind "unknown" with `entry_point: Some(path)` for an orphan in a tool bin dir (mcp_updates.rs:618-628). check_mcp_updates probes any `Some(ep)` (mcp_updates.rs:865-867). Test installers_are_read_from_disk_for_every_kind lines 1088-1094 asserts the orphan IS probed. So an arbitrary executable in ~/.local/bin that no installer claims is launched with --version.
- Minimal fix: return entry_point None in the orphan branch (keep the note); flip the test assertion at line 1093 to None.

P1-2 (Live resource hygiene / surface errors): probe timeout is not enforced when the entry point spawns a child (pip Windows launchers do).
- probe_entry_point (mcp_updates.rs:712-727): after kill() of the parent, out.join()/err.join() wait for EOF on pipes the orphaned child still holds. The grandchild is never killed.
- Reproduced the mechanism with node: parent killed at 10.0s, pipes closed only at 19.4s when the grandchild exited (scratchpad: hang/probe.mjs, hang/fake-server.cmd). With a long-lived stdio server as grandchild, the GET /api/v1/mcp-servers/updates blocks indefinitely and leaves the server process running.
- Minimal fix: kill the whole tree (Windows: `taskkill /F /T /PID`; unix: process group), and do not join the reader threads after a timeout (detach them, or drop the pipes after kill).

P2-1 (surface errors): registry failure is shown once. check_mcp_updates stamps checked_at even when every fetch failed (mcp_updates.rs:852-861) and warnings are not cached, so the next same-day GET returns no warning and no latest version with no explanation. Fix: only stamp checked_at when all fetches succeeded, or cache the warning.

P2-2 (repo hygiene): web/src/api/capabilities.ts is now UTF-16LE on disk (BOM-less; od shows NUL bytes), HEAD is UTF-8. git reports it as binary, so the diff is not reviewable. tsc still accepts it. Re-save as UTF-8 before commit.

Other advisories (non-blocking): version_newer treats 1.1.0rc1 as equal to 1.1.0 so no update is shown for a prerelease install (mcp_updates.rs:758-776); probes re-run daily, not only on size/mtime change (extra work, not a violation).

## Advisory Notes
- P2-1 and P2-2 above; prerelease comparison; daily probe re-run.
- Passing: POST ignores program/package fields; uvx/npx pin and missing uv refusal paths; cache one-day stamp and per-binary stamp logic.

Verdict: FAIL

## Reply (kb-qa · 2026-12-08T12:51:17Z)
## Re-audit of T001 after C151 fixes: PASS

Ponytail Diff: probe_with_timeout, kill_tree, and the orphan branch reviewed in the current mcp_updates.rs. Orphan returns installer "orphan" with entry_point None (line ~623). Registry warnings persist in the cache and repeat on same-day reuse. capabilities.ts is UTF-8 text (the earlier NUL bytes are now the \u0000 escape).

Testing Ladder:
- unit: cargo test --workspace exit 0; sync mcp_updates tests pass (54 in skilldeck-sync), including probe_timeout_holds_when_a_child_keeps_the_pipes, a_registry_error_is_a_warning_not_a_guess, check_reports_versions_health_and_caches_for_a_day (orphan probe closure panics on localbin).
- integration: server test mcp_update_runs_only_what_skilldeck_found_on_disk ok.
- component: typecheck exit 0; node --test tests/*.test.ts 26/26.
- e2e: not re-run; builder's isolated-daemon log stands. Read-only GET against :3847: 11 servers, claude-desktop browser-use installer=orphan health=not_checked, Claude Code and Antigravity browser-use pip 1.0.9 starts. No POST sent.

Positive + Pluto Witness: pip/uv/npm/uvx/npx/script/remote kinds unchanged and passing; orphan and interpreter entries never probed; hostile names rejected before URL or command.

Advisory Notes:
- Isolated re-run of the timeout test x2 left no PING.EXE. A single stray ping -n 30 (parent already gone) was seen once after the full workspace run at about the same time and was not reproduced. Worth watching; the test does not assert that no child survives.
- kill_tree on a launcher that has already exited (empty pipes) calls taskkill on a dead PID, which can't reach children that were detached by start /b. Harmless here; consider a note.
- The probe loses the launcher's own output when pipes stay open after exit; it reports "starts" with no version line. Acceptable.

Verdict: PASS
