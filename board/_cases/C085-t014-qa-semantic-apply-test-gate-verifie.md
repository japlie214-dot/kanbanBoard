---
id: C085
title: "T014 QA: semantic_apply test gate verified (PASS with notes)"
kind: qa
author: kb-qa
created_at: "2026-12-03T09:27:52Z"
updated_at: "2026-12-03T09:27:52Z"
tickets:
  - "snowball/mcp/T014"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T014\": \"Enforce the semantic_apply test gate\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-03T09:27:52Z)
## Ponytail Diff
- Commits 7a71825 and cf284bb touch mcp/ and tests/ only; no sbcore/ files (git show --stat). The gate is a small, contained change in semantic_workflow_entry.py (_scratch_compile, _workflow_binding, _test_recorded, test and apply branches), with the generated procedure matching it.
- Validation is kept: redirect check fails closed; scratch cleanup is verified before a pass is recorded.

## Testing Ladder
- unit: 16 passed (3 Prove files); 176 passed for tests/test_mcp_*.py.
- integration: n/a: the live run below covers the wired tool path.
- component: n/a: the Snowflake session is stubbed in tests (see Test-Fidelity).
- e2e (live, throwaway DEV_DB.DNA.SV_QA_GATE_T014_20261203): steps 1-6 as in the evidence file. Apply before test refused; test passed with scratch dropped; apply created the view; bad column failed compile and apply refused; pass did not carry over to a changed query ID; SHOW SEMANTIC VIEWS LIKE 'SV_ZZ_TEST%' -> 0 rows.

## Positive + Pluto Witness
- Positive: passing test on a valid draft unlocks apply, live.
- Witnesses: no-test apply refused; failed compile refused; changed query ID refused.
- Bypass review: binding covers query ID, snapshot, actor, target and statement hash, so replays across IDs or targets are refused. No tool-path bypass found.

## Advisory Notes
- P2: _scratch_compile runs DROP SEMANTIC VIEW IF EXISTS on a hash-derived name without a pre-existence check; add a guard.
- P2: the test-stub session uses hand-written error strings; consider pinning a captured Snowflake SHOW/compile fixture.
- P2: the create-path apply after a target appears within the 60-minute window was not tested live.
- Doc limits are stated honestly; the shared-role journal is documented as not a security boundary.
- Throwaway view left in place (not deleted): DEV_DB.DNA.SV_QA_GATE_T014_20261203.
- Not part of T014: sbcore/ has uncommitted working-tree changes (not from these commits).

Verdict: PASS
