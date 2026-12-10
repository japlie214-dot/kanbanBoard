---
name: mcp
state: active
summary: Snowflake-managed Snowball MCP with executable parity and safe autonomous semantic workflows
repo: .
---

# Snowball MCP roadmap

Updated 2026-12-03. Delivery remains in progress; implementation is not equivalent to QA certification.

## Contracts and boundaries

- Build UDF first, then a procedure, compare equivalent behavior, and promote the better fit. Match Snowball executable capabilities where practical.
- Use the Snowflake-managed analytics MCP; leave the separate SQL execution MCP untouched. Use its built-in `sql_exec_tool` rather than building a duplicate query tool. Deploy Snowflake changes with SnowballWrite (`sbw write --file ... --apply`), not the read-only SQL tool. `sql_exec_tool` blocks inserts, so server-side writes must come from a Snowball tool procedure.
- Semantic writes are autonomous through MCP only, using `IT_AI` in `DEV_DB.DNA`, limited to Snowball-managed `SV_*` views. Keep executable approval behavior unchanged. The shared-role audit is operational, not tamper-proof; provenance checks and DDL are not atomic against other writers.
- Query IDs identify result-backed draft snapshots, generally available for 24 hours subject to Snowflake result access.
- Claude's analysis app owns datasets, profiling presentation, local analysis, and charts. Exclude general stage put/rm, catalog comment mutation, authentication, and per-user server configuration. Chunky and cancel remain undecided.
- If more than 10 tools are exposed, assess exactly `help` and `execute` only after safe managed code-mode feasibility is proven. A typed dispatcher is not code execution and is not approved.
- Versioning uses Snowflake's native `GET_DDL` text stored in the existing audit table; no claim/evidence registry that agents must curate (rejected: agents will not stay consistent at scale).
- The `test` action is advisory for now and does not gate `apply`. Enforcing it (exact candidate compile and equivalence proof) is a release-blocking item.

## Progress and remaining milestones

1. **Discovery and semantic reads: done.** `find`, `inspect`, semantic find/inspect/query and array-input adapters are deployed. T009 (find and inspect parity, semantic coverage) passed independent QA.
2. **Query-ID semantic workflow: done.** draft, section edit, apply and the new `history` and `revert` actions are deployed and verified through the refreshed connector. Every successful create or edit stores its `GET_DDL` text; `revert` prepares an ordinary draft that `apply` writes. Not yet tested: grants after a revert; views edited outside the tool show only a warning.
3. **Draft presentation, comment editing and syntax reference: done.** Ordered sections, header tip, comment edits and `help` topics (V002) are deployed and live-verified.
4. **Executable parity and benchmarking.** T009 done. T007 and T008 remain open: equivalent UDF/procedure comparisons and remaining semantic operations and errors.
5. **Read-only stage access.** T010 (list) is built locally with 16 tests but blocked on live proofs and the tool-count threshold. Do not add stage put/rm.
6. **Analysis app and datasets.** Secure result transfer into the analysis app and the dataset/profile lifecycle. T003 and T006 remain open.
7. **Tool surface, result budgets and code mode.** T002 and T005 remain open. Nine tools are exposed today (the SQL tool plus eight Snowball tools); adding stage tools crosses the ten-tool threshold.
8. **Evidence store and role scoping.** `SB_MCP_EVIDENCE_V001` and a caller-rights payload-only writer are deployed; SCOPE_ROLE defaults to the writer's role. The row access policy (parent sees children, siblings isolated) is T011, blocked on a role that can create the policy; until then rows are not role-scoped. Real agent and parent role names are unknown.
9. **Test gate.** Server-enforced validation before `apply`: exact compile of the candidate, equivalence evidence, and a fix for the check-to-DDL race. Local framework and the strict SQL-to-YAML subset parser exist but are not deployed as a gate.
10. **Hardening and release.** Document query tagging, exercise authorization, size limits, uncertain outcomes, concurrency and recovery; finish native integration tests, executable parity checks, independent QA and release documentation.

## Next execution sequence

- Decide the tool-surface path: stage tools versus code-mode assessment, since they interact through the ten-tool threshold.
- Finish T007 and T008 parity work, then stage access or analysis-app transfer, whichever the tool-surface decision unblocks.
- Resolve the test gate and the row access policy before release; both are release-blocking.
- Debug leftovers to remove by an admin: `SB_MCP_EVIDENCE_DBG_P_V001`, `SB_MCP_EVIDENCE_DBG2_P_V001`, `SB_MCP_EVIDENCE_DBG3_P_V001`, and scratch view `SV_SB_VERSION_TEST_20261203`.
