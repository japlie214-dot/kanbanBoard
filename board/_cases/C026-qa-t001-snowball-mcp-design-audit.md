---
id: C026
title: QA T001 Snowball MCP design audit
kind: qa
author: kb-qa
created_at: "2026-11-30T05:12:17Z"
updated_at: "2026-11-30T05:12:17Z"
tickets:
  - "snowball/mcp/T001"
projects:
  - "snowball"
epics:
  - "snowball/mcp"
ticket_titles_json: "{\"snowball/mcp/T001\": \"Define Snowflake-managed MCP scope and architecture\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-11-30T05:12:17Z)
## Ponytail Diff
- Scope: documentation only. Reviewed untracked files mcp/README.md (52 lines), mcp/tool-map.md (51), mcp/code-mode-feasibility.md (37). No code, no deployment, no Snowflake or account change, no real data.
- Shape: 12 logical operations (rows 1-12) match the approved direction; exactly two exposed tools (help, execute) is stated as conditional on the >10 threshold; app owns datasets/play/chart; stage put/rm, catalog comment and auth tools are excluded; semantic_apply is marked as a gated mutation. No out-of-scope drift found.
- Hypotheses checked: (a) the design claims code execution is proven (no; feasibility doc lists three candidate paths, none proven, and explicitly says the typed dispatcher is not code execution); (b) cited public figures misquoted (none found); (c) unmarked mutation path via stage_search or semantic_propose (flagged as advisory, see below).

## Testing Ladder
- Prove command (ticket ## Prove): PASS. It is text-presence only and is not implementation or security proof.
- unit: n/a: no code under test; design docs only.
- integration: n/a: no Snowflake-managed MCP deployment authorized or present; T005 owns that proof.
- component: n/a: no client or artifact built.
- e2e: n/a: no deployed system.
- Public-document citation checks (fetched this session):
  - Snowflake managed MCP doc: 50-tool maximum per server confirmed; 250 KB truncation for generic UDF/stored-procedure tools and SYSTEM_EXECUTE_SQL confirmed; automatic supplementary tools (ASYNC_AGENT_RUN_STATUS, AGENT_RUN_RESULT, ASYNC_AGENT_RUN_CANCEL) added when CODING_AGENT or CORTEX_AGENT_RUN is present confirmed.
  - Claude connector building doc: approx. 150,000 characters for claude.ai/Desktop tool results and 25,000 tokens for Claude Code (MAX_MCP_OUTPUT_TOKENS) confirmed.
  - Claude Code MCP doc, "MCP output limits and warnings": 25,000-token default, spill-to-file over token limit, and 50,000-character text threshold confirmed. README's spill-to-file wording is accurate.
  - Cloudflare Code Mode blog: one code-execution tool in example, schema to TypeScript API, isolated sandbox confirmed; README correctly says it is not proof of a Snowflake two-tool design.
  - Not fetched in this audit: CODING_AGENT "stage writes" statement, Snowflake default owner-rights and EXECUTE IMMEDIATE statements. Treated as unverified, not as errors.

## Positive + Pluto Witness
- Positive: tool-map.md lists the 12 candidate operations with Snowball sources; README.md lists the Claude artifact split and the MCP exclusions; code-mode-feasibility.md records the exact-two conditional and open execution paths. Consistent with the approved direction.
- Negative/boundary witnesses present in the docs: put/rm, comment and auth excluded (README, tool-map); help must not reveal inaccessible operations; 250 KB truncation must not be labelled complete; typed dispatcher not substituted for code execution; semantic_apply requires exact-preview approval and audit; caller-rights and multi-statement SQL bypass risks named.
- Gap: the negative cases are listed as categories with no concrete witness vectors. This is acceptable for a design ticket but must be defined in T005.

## Advisory Notes
1. tool-map row 12 (stage_search) says "read-only index construction and refresh" yet also says publish writes a shared manifest. Clarify before implementation whether refresh writes anything to Snowflake.
2. tool-map row 8 (semantic_propose) and row 9 (semantic_apply) are gated in text, but the gate's enforcement point is deferred. Keep it in T004 and T005.
3. code-mode-feasibility.md negative-test categories need concrete witness inputs in T005.
4. Verify the uncited-in-this-audit statements listed above before relying on them.

Verdict: PASS (design-only; advisory notes are P2; no P0/P1 proven). Not a proof of implementation or security.
