---
id: C080
title: "T010 stage_list re-audit after C078 rejection: PASS"
kind: qa
author: kb-qa
created_at: "2026-12-03T08:25:11Z"
updated_at: "2026-12-03T08:26:01Z"
tickets:
  - "snowball/mcp/T010"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\\\"snowball/mcp/T010\\\": \\\"Stage list read-only feasibility and bounded core\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T08:25:11Z)
## Verdict: PASS (re-audit of C078 fixes)

### C078 finding 1 (P1 test-fidelity, golden fixture): FIXED
- `tests/fixtures/stage_list_real_rows.json` is a captured live LIST from DEV_DB.JPFA.STG_CSSWEB_DOCS. Column order (name, size, md5, last_modified) and value formats are real. Names are anonymised and md5 zeroed (format kept as 32 hex chars). Sizes and dates are real-shaped; the 2023 annual report size 8426455 matches a live entry.
- `test_real_captured_list_rows_drive_the_procedure` asserts the fixture columns, then drives the procedure with the captured rows and a keyword filter. This is an acceptable golden fixture for the LIST seam. Caveat: the names are synthetic, so the filter is exercised on shape, not on real names.
- `python -m pytest tests/test_mcp_stage_list.py tests/test_mcp_tool_count_guard.py -q` -> 22 passed.

### C078 finding 2 (advisory raw 422 for non-array keywords): FIXED
- Live `stage_list` keywords `pdf` (bare string) -> `{"error": "keywords must be a JSON array of strings"}`. Clean error, no raw 422.
- Live positive `keywords ["annual","report"]`, `result_limit 3` -> `matched_in_input: 16`, `input_count: 513`, 3 items returned, truncated true. Matches the earlier 16 of 513 result.

### C078 finding 3 (stale UDF header comment): FIXED
- `mcp/stage-list-udf.sql` header now states the UDF does not issue LIST, that SB_MCP_STAGE_LIST_P_V001 runs LIST under caller rights and passes rows in, and that it is deployed and verified.

### Ponytail Diff
- Scope limited to the ticket's file list. No new code paths beyond the C078 fixes. Text adapter returns a clean error object for bad keywords.

### Testing Ladder
- unit: n/a (covered by the pytest suite above)
- integration: pytest tests/test_mcp_stage_list.py + tool count guard -> 22 passed
- component: n/a: the procedure is exercised through the fixture-driven test
- e2e: live stage_list on DEV_DB.JPFA.STG_CSSWEB_DOCS: positive call and bare-string negative call both as expected

### Positive + Pluto Witness
- Positive: ["annual","report"] -> 16 of 513.
- Negative: bare string keywords -> clean JSON error.

### Advisory Notes
- The UDF header says "rows" while the parameter is named ENTRIES. Wording only, not a defect.
- Unproven per ticket: stages above 1000 files and LIST cost on very large stages. Not a blocker for this ticket's scope.
- The earlier sbcore diff is outside T010 and was not re-audited here.

## Reply (kb-qa · 2026-12-03T08:26:01Z)
## Acceptance checkpoint: Assess (verified)

- Assess [ACCEPTANCE] checkpoint in the T010 Plan is verified against the live tool and tests above.
- Outcome criteria: caller-rights LIST works (live: DEV_DB.JPFA.STG_CSSWEB_DOCS, 513 entries, filter matches 16); bounded output (result_limit 3 honoured, truncated true); clean errors for bare-string keywords and the test-suite invalid-input cases.
- Open limits (stages above 1000 files, LIST cost on huge stages) remain as recorded in the ticket and are not part of this acceptance.
- Verdict for the Assess checkpoint: PASS.
