---
id: C208
title: "T099 QA round 1: FAIL (inspector where box coerces numeric text)"
kind: qa
author: kb-qa
created_at: "2026-12-11T06:07:13Z"
updated_at: "2026-12-11T06:07:13Z"
tickets:
  - "memberberries/release/T099"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T099\": \"Version 0.50.0: inspector search takes form and property filters\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T06:07:13Z)
## Ponytail Diff
Scope read from raw `git diff` (12 files, 92 insertions, 22 deletions). Code is minimal: `web.rs` adds `where` to the `args()` allow-list and one loopback test block; `viewer.rs::search` builds a filter from `form` and a JSON `where` string and calls the existing `crate::search_filter` and `run_search_filtered` (both pre-existing in main.rs, not changed). `viewer.html` adds two inputs and `readWhere` plus `askMemb` wiring. Version files all read 0.50.0 (Cargo.toml, Cargo.lock memb entries, four package manifests, wiki/Phase-Coverage.md). `cargo fmt --all -- --check` exit 0.

Hypotheses checked:
1. Parser coerces text that looks numeric. Confirmed (F1).
2. Repeated property name in the box is silently overwritten. Confirmed, minor (F2).
3. Duplicate key inside the `where` JSON object is accepted (serde keeps last). Confirmed, minor (F3).
4. Server-side limits (1-8 properties, 64-byte keys, 256-byte values) and the security posture hold. Not refuted.

## Testing Ladder
- unit: `cargo test -p memb web::` gives 3 passed (serves_html_and_protects_snapshots_over_loopback, authorizes_only_exact_local_requests_and_get, preserves_query_parameters_as_text).
- integration: `cargo test --workspace --no-fail-fast` exit 0, 51 result blocks, no FAILED or panicked lines. Known flakes did not fire.
- component: n/a: viewer.html has no DOM test harness. `readWhere` was extracted from the page source and run under Node (results below).
- e2e: live `memb web` on the scratch store (127.0.0.1:7741) with curl and the X-Memb-Viewer header. Browser click-through not run: the private key was not printed into the transcript, so the page itself was not driven.

## Positive + Pluto Witness
Positive (200): form=claim (0 hits, pocket has 4 claims), form=knowledge (reads as fact, hits), where={"status":"accepted"} (hits), where={"a":1.0 style numbers accepted, where={"flag":true} accepted, where={"ü漢":"x"} unicode key accepted, 256-byte value accepted, a 256-byte value of y accepted, where with trailing space accepted.

Witness (400, static messages, nothing echoed): form=Not A Form ("form must be a form name"); where={} and where=[1] and where={"status":[1]} and where={"status":null} and where={"a":{"b":1}}; where=not-json and a trailing "}" ("where must be properties"); 9 properties ("must be an object of 1 to 8 properties"); 257-byte value and 65-byte key ("up to 64 bytes ... up to 256 bytes"); duplicate where and duplicate form (duplicate query parameter); form=fact&foo=1 (unexpected query parameter). POST gives 405. Missing key gives 403. Wrong Host gives 403. Query of 9000 bytes gives 431.

Node run of `readWhere` (viewer.html): "status=accepted, owner=Dewi" gives {status:"accepted",owner:"Dewi"}; "year=2026" gives {year:2026}; "flag=true" gives {flag:true}; "x=1,2" gives {x:"1,2"}; "a=b=c" gives {a:"b=c"}; "oops" and "=v" are refused; "code=007" gives {code:7}; "a=1.0" gives {a:1}; "a=1, a=2" gives {a:2}.

## Checkpoint Verification (Execution Log A1-A4)
- A1 (`where` on /api/search, web test extended): reproduced. The extended assertions are present in web.rs and 3 tests pass.
- A2 (page boxes and parser): server half reproduced with curl. The browser run in the log was not re-run. The parser half is where F1 lives, so the A2 claim that text is exact is not met for numeric-looking text.
- A3 (tests, browser check, docs): wiki/Inspector.md and CHANGELOG 0.50.0 are consistent with server limits. fmt is clean. The browser part is not reproduced (see e2e).
- A4 (bump, CHANGELOG, workspace tests): reproduced. Workspace suite exit 0.

## Findings
- F1 (P1, correctness, viewer.html readWhere ~line 545): `code=007` is sent as {"code":7}. store matching in memb-rag/src/lib.rs (Filter::matches, ~line 111) uses strict equality, so a text property "007" returns no hits. wiki/Inspector.md and CHANGELOG 0.50.0 say text is exact. Minimal fix: coerce only when the number round-trips, e.g. `&&String(Number(raw))===raw` on the numeric branch.
- F2 (P2, correctness, readWhere): repeated name `a=1, a=2` silently keeps the last value. Advisory: refuse duplicates with a named message.
- F3 (P2, standards, server): duplicate key inside the `where` JSON object (`{"k":"v","k":"w"}`) is accepted and keeps the last value. Not a security issue. Advisory.

## Advisory Notes
- No new query parameter besides `where`; `form` already existed in the web allow-list. GET-only and key header unchanged. No path or user text echoed.
- The inspector filter is a UI convenience over an unchanged endpoint; no store, ranking or other endpoint changes.

## Verdict: FAIL
Reject with F1 (P1). Fix F1 and re-run `web::` plus the page check. F2 and F3 may be taken or left as advisory.
