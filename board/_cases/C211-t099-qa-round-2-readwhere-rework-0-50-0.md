---
id: C211
title: "T099 QA round 2: readWhere rework (0.50.0)"
kind: qa
author: kb-qa
created_at: "2026-12-11T06:31:31Z"
updated_at: "2026-12-11T06:31:31Z"
tickets:
  - "memberberries/release/T099"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T099\": \"Version 0.50.0: inspector search takes form and property filters\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:31:31Z)
## Ponytail Diff
- 12 files, matches the ticket Scope. Changes: web.rs (where parameter and test), viewer.rs (search takes form and where), viewer.html (two boxes, readWhere, askMemb), wiki/Inspector.md, CHANGELOG 0.50.0, version files (Cargo.toml, Cargo.lock, four package manifests, wiki/Phase-Coverage.md). No store, ranking or other endpoint changes.
- readWhere now: number only when finite and String(Number(raw))===raw; true/false as booleans; blank comma segments skipped; a repeated name refused before any request. Shape is minimal and no validation was removed.
- No House rule removed or weakened (QA.md edits_by_this_ticket empty).

## Testing Ladder
- unit: `cargo test --workspace --no-fail-fast` exit 0, 51 `test result: ok` lines, no FAILED, no panic. Known flakes did not occur.
- unit/integration: `cargo test -p memb web::` 3 passed (serves_html_and_protects_snapshots_over_loopback, authorizes_only_exact_local_requests_and_get, preserves_query_parameters_as_text). Run twice; the second was a cached run to grep output.
- component: readWhere extracted verbatim from crates/memb/src/viewer.html and run under Node (not a checked-in test).
- e2e: n/a: browser check not repeated this round; the change is parser-only and checked under Node. Round 1 browser check is in the ticket log.

## Positive + Pluto Witness
- Positive: form=claim with where={status} gives 200; form=knowledge accepted; y=2026 read as number 2026; note=hello, world stays one value; a=1,,b=2 gives {a:1,b:2}.
- Witness (current viewer.html under Node): code=007 -> "007"; z=1.0 -> "1.0"; nan=NaN -> "NaN"; inf=Infinity -> "Infinity"; ninf=-Infinity -> "-Infinity"; m=-0 -> "-0"; p=+5 -> "+5"; e=1e3 -> "1e3"; status=accepted, and status=accepted, (trailing comma) -> "accepted"; a=1, a=2 refused "where names a twice"; =5 refused.
- Server witnesses (web::tests): form=Not A Form, where={}, where=not-json, where=[1], where={k:[1]} all 400.

## Test-Fidelity
- Mock-fidelity: n/a, no external CLI or HTTP output is parsed.
- e2e seam: pass; loopback exchanges hit the real router for /api/search with form and where.
- Surface errors: pass; a refused where names the rule in the 400 text and the page shows it.
- Live resource hygiene: no leaked handles seen in the run log.

## Round 1 findings
- C208 F1 (P1, numeric text coerced): RESOLVED. 007 and 1.0 stay text.
- C208 F2 (P2, repeated name silently last-wins): RESOLVED. Refused.
- C208 F3 (P2 standards, duplicate key in where JSON on server): STILL OPEN, not pre_existing, advisory per coordinator.

## Found in this round and fixed before verdict (not carried as findings)
- Trailing comma (status=accepted,) became text "accepted,", silently zero hits. Coordinator fixed; now {"status":"accepted"}.
- NaN, Infinity, -Infinity coerced to null and refused. Coordinator fixed; now text.

## Advisory Notes
- C208 F3 (P2): server still accepts a duplicate key in the where JSON. The page cannot produce it.
- readWhere has no checked-in test; its false-positive cases exist only in the Node run above. Reviewer notes ask for adversarial tests on classifier heuristics; recommend adding a page-parser test next ticket.
- CHANGELOG 0.50.0 and wiki/Inspector.md do not yet say that blank comma segments are skipped (the trailing-comma fix). Doc gap only.

## Checkpoint Verification
- A1 (web.rs tests cover form and where refusals): verified in the test run.
- A2 (page boxes and readWhere): verified under Node.
- A3 (wiki and CHANGELOG match the rework): verified except the blank-segment note above.
- A4 (0.50.0 everywhere, workspace tests pass): verified; Cargo.toml, Cargo.lock and four manifests show 0.50.0.

Verdict: PASS (approve with advisory notes). Standards: QA.md sha256:1ea6f4b72041.
