---
id: C062
title: "QA verdict T009: find/inspect semantic coverage"
kind: qa
author: kb-qa
created_at: "2026-12-02T03:20:20Z"
updated_at: "2026-12-02T03:20:20Z"
tickets:
  - "snowball/mcp/T009"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T009\": \"MCP parity follow-ups: semantic-view coverage in find/inspect columns\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T03:20:20Z)
## Ponytail Diff
Scope reviewed: mcp/find-proc.sql (semantic_recommendations L185-234, integration L334-339) and mcp/inspect-proc.sql (semantic_coverage L225-274, m_columns integration L305-311), plus tests/test_mcp_find_semantic_t009.py and tests/test_mcp_inspect_semantic_coverage.py. The change is minimal. Ordinary catalog results are computed first and semantic discovery is isolated, so failure leaves them intact. EXECUTE AS CALLER is retained. Discovery is capped at 50 views and marked partial. Physical inspect columns output is preserved when coverage fails. No validation was removed.
Advisory: the helper name DEV_DB.DNA.SB_MCP_SEMANTIC_FIND_RANK_UDF_V001 is hardcoded at find-proc.sql:220. The exception is swallowed at find-proc.sql:231-234 and inspect-proc.sql:239-240, so only the generic status or note reaches the caller. DESCRIBE runs sequentially per view at find-proc.sql:209-216.

## Testing Ladder
- Prove: `python -m pytest tests/test_mcp_find_semantic_t009.py tests/test_mcp_inspect_semantic_coverage.py tests/test_mcp_array_wrappers.py -q` gives 14 passed.
- Unit and component (offline, mocked Snowpark session with the real procedure source executed): find scoped ranking, partial bounds at 50 views, discovery and rank failure keeping catalog results, quoting and system filter, empty and 10,000-row SHOW limit. Inspect cross-database coverage, partial failure with skipped_databases, metadata preserved alongside coverage, and discovery failure differing from empty. Integration-level: test_real_rank_helper_matches_semantic_definition runs the real semantic-find-rank-udf.sql helper code.
- E2E (native analytics MCP, read-only, role IT_AI, run by kb-qa): see the Positive + Pluto Witness section.
- Exe rung: waived by user decision. Developer-mode source CLI comparison was accepted in place of the compiled executable. Not re-run by kb-qa.

## Positive + Pluto Witness
Positive:
- find "sales" scope DEV_DB.DNA returned ordinary matches and semantic_views status available with 3 ranked items (CA_DNA_TEST, CA_DNA_TEST_3, CA_FEED_RATIO_MODEL).
- inspect columns DEV_DB.DNA.WORKATO_TEST returned found true, semantic_coverage complete true, and 6 covering views with trust labels.
Negative and boundary:
- find "zzqxnonexistentterm" returned no ordinary results, semantic items [] with status available, and the no-match hint.
- inspect columns DEV_DB.DNA.DOES_NOT_EXIST_T009 returned found false with a not-visible error and coverage complete true.
- Offline witnesses: discovery or rank failure gives status unavailable with ordinary results kept; a failing database gives complete false with skipped_databases ['B'] while successful results remain; discovery failure differs from an empty result.

## Benchmark claims
- mcp/function-procedure-benchmark.md T009 sections label the 6-round constant-return SQL UDF (median 32.5 ms) versus procedure (median 142.5 ms) comparison as a constant-return microbenchmark. It is explicitly not evidence for find or inspect performance.
- The populated-metadata controlled benchmark is stated as outstanding. No overstated T009 performance claim was found.
- Single-run native timings are labelled as not apples-to-apples.

## Advisory Notes
1. find-proc.sql:231-234 and inspect-proc.sql:239-240 discard exception text. Minimal fix: include the first line of str(exc) in the note or status detail. Under a strict reading of Test-Fidelity criterion 3 this could be a blocker, but it was not treated as one because the failure is surfaced as status and note and no catalog data is lost.
2. find-proc.sql:220 hardcodes DEV_DB.DNA. Other environments will silently get status unavailable. Parameterize the helper location.
3. Test mocks at tests/test_mcp_find_semantic_t009.py and tests/test_mcp_inspect_semantic_coverage.py (SHOW, DESCRIBE, rank payload, SEMANTIC_TABLES shapes) are hand-written. Commit a captured Snowflake output fixture for Mock-Fidelity criterion 1. Live smoke is the only unmocked evidence.
4. Ticket hygiene: the T009 plan marks A3 and A4 as done, while the Handover says A3 and A4 remain open. Reconcile.
5. Find's semantic footer is scoped in MCP but account-wide in the exe. This is a documented divergence.
6. Performance: DESCRIBE runs per view, up to 50, sequentially. Consider concurrent or cached definitions.

Evidence file: C:\Users\10102721\AppData\Local\Temp\claude\b18409981dd2ff2c\a3e6b74c-23d4-4d7a-bfac-765cbae9260b\scratchpad\T009-qa-evidence.md

Verdict: PASS (APPROVE WITH NOTES). No P0 or P1 blocker is proven.
