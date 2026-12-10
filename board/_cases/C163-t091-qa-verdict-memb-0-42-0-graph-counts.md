---
id: C163
title: "T091 QA verdict: memb 0.42.0 graph counts and chunk gate"
kind: qa
author: kb-qa
created_at: "2026-12-10T00:56:55Z"
updated_at: "2026-12-10T00:56:55Z"
tickets:
  - "memberberries/release/T091"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T091\": \"0.42.0: graph counts cover live nodes; chunk gate and credential refusal tested\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-10T00:56:55Z)
## Ponytail Diff
- crates/memb-store/src/lib.rs (Store::graph): `counts` now built from `active` only; `retired = list.len() - active.len()` is computed from the same filtered list, so it is 0 when include_inactive is false and equals the listed non-active count otherwise. Minimal, no validation dropped. `"retired"` added to the reply JSON only. Node `status` serializes lowercase (memb-core NodeStatus, rename_all = "lowercase"), matching the page's `n.status==='active'` check.
- crates/memb/src/viewer.rs: chunk() gate and secret refusal moved into scroll_gate(capture_on, memory_off) and shown_if_clean(chunk). Behavior unchanged: same error strings, same order (gate before read, secret check before return).
- crates/memb/src/viewer.html gstats: live count plus "(+M retired)" only when M > 0. Shape is sound.
- No store format, tool or form change. Version and doc edits in the tree are the expected bump.

## Testing Ladder
- unit: `cargo test -p memb --bin memb -- viewer:: web::` -> 10 passed, 0 failed (includes graph_counts_cover_live_nodes_and_retired_ones_are_listed_apart and chunk_words_are_gated_and_credentials_are_never_shown).
- integration: graph test drives a real Store (Store::open on a temp dir, remember, retract) through graph(); not a stub. Temp store removed after. Real ~/.memberBerries store and daemon not touched.
- clippy: `cargo clippy --workspace --all-targets -- -D warnings` -> clean.
- component (page script): extracted the single inline script from viewer.html to scratchpad and ran `node --check` -> syntax OK.
- e2e: n/a: no live daemon or browser run in this audit (read-only scope). The HTML path is verified by syntax check and code reading only.
- Prior full run (carried, not re-run here): cargo test --workspace 535 passed.

## Positive + Pluto Witness
- Positive: retired=0 on the default graph; counts.total = 1 with one active and one retracted node.
- Witness (retired node): with retired=1 the reply lists 2 nodes, counts.total = 1 (retracted node excluded), counts.topics = 1, retired = 1.
- Witness (gate): scroll_gate(false,false) and scroll_gate(true,true) both refuse; scroll_gate(true,false) allows.
- Witness (credential): a chunk containing an sk- style key is refused with "credential" in the message and is not returned; plain words pass.

## Advisory Notes
- The gate is tested as a pure function; the three-line call inside chunk() (capture_enabled / is_memory_disabled) is not exercised through chunk() directly. Acceptable for a unit-level claim, consistent with the Outcome wording.
- The "(+M retired)" label is verified by code reading and node --check only, not by rendering the page. Worth a browser look at the next release, not a blocker.

Verdict: PASS
