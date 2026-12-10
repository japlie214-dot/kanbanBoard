---
id: C078
title: "T010 QA verdict: stage_list (FAIL, test fidelity)"
kind: qa
author: kb-qa
created_at: "2026-12-03T08:21:57Z"
updated_at: "2026-12-03T08:21:57Z"
tickets:
  - "snowball/mcp/T010"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T010\": \"Stage list read-only feasibility and bounded core\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T08:21:57Z)
## Verdict: FAIL (P1, Test-Fidelity golden fixture)

### Ponytail Diff
- Files: mcp/stage-list-udf.sql, mcp/stage-list-proc.sql, mcp/stage-list-text-proc.sql, stage_list entry in mcp/server-analytics.sql (GENERIC, readOnlyHint true), tests/test_mcp_stage_list.py, benchmark section in mcp/function-procedure-benchmark.md.
- Shape is reasonable: the text adapter parses KEYWORDS and type-checks it, the proc validates stage path with a strict regex (identifiers and `/` path only, no quotes, no `;`), and LIST runs under EXECUTE AS CALLER. Filtering is delegated to the UDF.
- Note: stage-list-udf.sql header still says "NOT a stage listing operation ... do not expose/promote as stage_list", which contradicts the deployed state (the UDF is live and used by the proc). Stale comment, fix it.

### Testing Ladder
- unit: `python -m pytest tests/test_mcp_stage_list.py -q` -> 19 passed in 8.05 s (matches the Prove expectation).
- integration/e2e (live connector stage_list, read-only):
  - DEV_DB.JPFA.STG_CSSWEB_DOCS, keywords ["annual","report"], result_limit 3 -> matched_in_input 16, input_count 513, 3 items, source_complete true, truncated true.
  - `python sb.py ls DEV_DB.JPFA.STG_CSSWEB_DOCS --match annual report --limit 3 --quiet` -> "16 of 513" with the same first three names. Parity holds.
  - DEV_DB.JPFA.NO_SUCH_STAGE -> one-line error "Stage ... does not exist or not authorized..." (no traceback).
- component/rung n/a: no UI surface.

### Positive + Pluto Witness
- Positive: as above.
- Negative, all rejected before any LIST statement:
  - Quoted identifiers `"DEV_DB"."JPFA"."STG_CSSWEB_DOCS"` -> "expected a fully qualified, unquoted stage path".
  - result_limit 0 and 101 -> "result_limit must be between 1 and 100".
  - Injection-style path `DEV_DB.JPFA.STG_CSSWEB_DOCS'; REMOVE @DB.JPFA.X; --` -> rejected by regex.
  - Path with apostrophe `.../it's` and trailing `;` -> rejected by regex.
  - keywords as bare string `annual` (not a JSON array) -> rejected, but as a raw MCP 422: "Failed with http status 422, error code -20001: Uncaught exception of type 'INVALID_JSON' on line 12 at position 6 ...". See Advisory.
- Scope check: none of the 7 modified sbcore files (cmd_chart, cmd_play, cmd_query, ledger, sqlguard, store, plus deleted cmd_export.py) is a T010 file. Their mtimes (2026-11-18 to 11-25) predate T010 (2026-12-03). Untracked sbcore/duckdb_writer.py is unrelated to stage listing. No sbcore reference to stage_list. build_out/exe-trial/standalone/entry.dist/sb.exe mtime is 2026-11-10, so the exe was not rebuilt by T010. Claim "exe untouched" holds. Read-only claim holds: LIST-only, no DML, no grant changes. Deployment of the UDF/proc objects in DEV_DB.DNA is the approved tool deployment, not stage mutation.

### Blocking finding (P1, reject)
1. Test-Fidelity golden fixture: tests/test_mcp_stage_list.py drives the procedure only through a hand-built fake Session with guessed LIST tuples such as ("STG/report.csv", 9, None, "yesterday"). The proc hardcodes column indices row[0] name, row[1] size, row[3] last_modified. The suite pins no captured real LIST output and includes no unmocked smoke run. The live run is recorded only in the ticket Handover and Execution Log. The shape was confirmed live today (sizes and dates render correctly), but it is not pinned, so the 19 passing tests do not prove the real seam.
   Minimal fix: commit a captured LIST fixture from DEV_DB.JPFA.STG_CSSWEB_DOCS (name, size, md5, last_modified) and use it in place of the guessed tuples. Optionally add an opt-in smoke test gated on a live connection.

### Advisory Notes (not blocking)
- Surface errors: the text adapter's INVALID_JSON exception escapes as a raw 422 with Snowflake internal line and position. The ticket Outcome claims "clean errors". Consider catching it in the adapter and returning {"error": ...} like the proc does.
- Stale header comment in mcp/stage-list-udf.sql (see above).
- Ticket hygiene: the Prove section says only "run pytest", with no live-smoke rung. The Handover says the ticket is "still blocked". The 08:19 force takeover from snowball-stage is recorded in the frontmatter note.
- Limits (unproven, already documented): stages above 1000 entries return an error, and LIST server-side cost on huge stages is untested.
