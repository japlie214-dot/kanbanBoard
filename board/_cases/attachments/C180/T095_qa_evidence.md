# QA Evidence: memberberries/release/T095 (0.46.0, search form and where)

Repo: C:\Projects\memberBerries (uncommitted working copy, branch build/memb)
Auditor: kb-qa

## Ponytail Diff

Raw diff read before the worker notes: crates/memb-rag/src/lib.rs (+99), crates/memb/src/main.rs (+102/-), crates/memb/tests/pocket_tools.rs (+52), CHANGELOG.md, wiki/Search.md, version files, crates/memb-rag/Cargo.toml (serde_json moved from dev-dependencies to dependencies, needed because Filter uses it in non-test code).

Hypotheses checked:
1. Filter applied before ranking in both paths. Confirmed: lexical candidates are retained and truncated to 10 after filtering in fuse_edges and fuse_with_params; vector candidates (hot_index in fuse_edges, vec_scored in fuse_with_params) pass through the same filter before the top-10 truncation.
2. Unfiltered search is unchanged. Confirmed: run_search_filtered calls search_explained when the filter is empty; active_filter() returns None for an empty filter; the lexical limit stays 10 without a filter.
3. Argument rules in the MCP tool. Confirmed in search_filter: form must be a valid form name; where must be an object of 1 to 8 properties; values must be text up to 256 bytes, number or boolean; key 1 to 64 bytes. The "search" arm refuses any argument other than query, pocket, form, where.
4. CLI parsing. Confirmed: repeated --where, --form and --json before or after the query; any malformed flag or extra positional sets usable=false and prints usage with exit 2.

Minimality: the change is confined to the stated scope. No store format change. Validation is not cut; error messages name the rule.

Advisory (no failure): the filter passes closure is written twice (fuse_edges and fuse_with_params). The thread-local FILTER is cleared only on normal return from search_explained; a panic inside it would leave the filter set on that thread. No panic path was demonstrated, so this is not a P1.

## Testing Ladder

- unit: n/a: no new unit test for Filter::matches or search_filter; both are exercised only through the integration test below (advisory).
- integration: PASS. `cargo test -p memb --test pocket_tools search_can_be_limited_by_form_and_by_property_values` -> 1 passed, 0 failed.
- component: n/a: the change has no component boundary beyond the MCP and CLI surfaces covered by integration.
- e2e: PASS. `cargo test --workspace --no-fail-fast` -> 24 "test result" blocks, all with 0 failed; no FAILED or panicked line. Log: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t095_ws.log
- CLI smoke (unmocked binary): `memb search --where` (no value), `memb search --form Bad --where x=1 hello`, `memb search hello extra`, `memb search --where status` each exit 2 with the usage line `Usage: memb search [--json] [--form <name>] [--where <property>=<value>]... <query>`.

## Positive + Pluto Witness

Positive:
- Unfiltered search lists all three "Orchard" nodes (watering, fencing, ladder).
- where {"status":"rejected"} lists only fencing.
- form "decision" plus where {"status":"accepted"} lists watering and ladder, not fencing.

Negative and boundary witnesses (all refused with isError, verified by the test):
- where {} (zero properties)
- where {"status":["a"]} (list value)
- form "Not A Form"
- extra argument "extra":1 alongside a valid query

Negative witness with no match: form "claim" over the decision nodes -> reply contains "0 nodes match".

Not witnessed by a test (checked in code only): where with 9 properties, a key over 64 bytes, a text over 256 bytes. Recorded as advisory.

## Test-Fidelity

- Mock-Fidelity: n/a: the diff does not parse an external CLI, HTTP or third-party schema. The test drives the real memb binary through its own MCP client (Client::start), with no stub.
- Real Wiring: PASS. The test exercises the live search tool over the real store path, including define_form, create_pocket and remember before search.
- Observable Failures: PASS. Refusals return the rule text (argument_rule for search names form and where); CLI prints usage and exits 2.
- Live Resource Hygiene: PASS. The test removes its temp root with fs::remove_dir_all.

## Advisory Notes

1. CLI and tool disagree on the legacy name. The tool maps `form: "knowledge"` to `fact` (main.rs:2189), and wiki/Search.md documents that. The CLI passes `--form knowledge` through unchanged, so it silently matches nothing. Suggest the same mapping in the CLI, or a note in the wiki.
2. Panic-safety of the thread-local FILTER: consider a drop guard in search_filtered so a panic cannot leave the filter set for the next unfiltered search on the same thread.
3. The two filter passes in fuse_edges and fuse_with_params could share one helper.
4. Add witnesses for the 9-property, 64-byte key and 256-byte text refusals.

## Verdict: PASS

All required rungs pass for the stated scope. The negative witnesses fail cleanly, and the unfiltered path is unchanged. No P0 or P1 findings. Advisory notes above are recorded, not blocking.
