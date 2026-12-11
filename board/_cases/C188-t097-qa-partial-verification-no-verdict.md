---
id: C188
title: "T097 QA: partial verification, no verdict yet"
kind: qa
author: kb-qa
created_at: "2026-12-11T02:38:14Z"
updated_at: "2026-12-11T02:38:14Z"
tickets:
  - "memberberries/release/T097"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T097\": \"Version 0.48.0: curator steered on multi-topic, claim-as-fact and chatter\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T02:38:14Z)
## Verdict: INCOMPLETE (no PASS or FAIL issued; ticket stays in verify)

### Ponytail Diff
- curator_mcp.rs check_graph: KNOWLEDGE_UPSERT topic guard (names_phrase, whole-word, 4+ chars, skips parents and acknowledged) and restate guard (words_of, >=3 words, 70% share). CLAIM_ADD, UPDATE and TOPIC_ADD branches are unchanged in the diff.
- Test-Fidelity: the new test drives the real curator MCP server (curator_server), so the seam is live. No mock payloads changed.
- Minor: the restate guard counts stopwords of 4+ letters (that, with, from), so a genuinely new fact can be refused and needs acknowledge_similar. Advisory only.
- Minor: CHANGELOG says "letters"; words_of counts letters and digits. Advisory only.
- Minor: wiki/Phase-Coverage.md is modified but not in the ticket file list. It is a version-text change only. Advisory only.

### Testing Ladder
- unit: memb-curator 39 passed (prompt test). memb unit 110 passed.
- integration: curator_server 7 passed, 1 ignored (real model). pockets a_write_still_succeeds... passed alone in 10.97s, under the 25s bound. curate 9 passed, 5 ignored.
- Full `cargo test --workspace --no-fail-fast`: 38 test binaries reported ok, 0 failures, through memb_rag. Still outstanding: memb_rag tail, memb-store, memb-embed, memb-core, the remaining suites. The run is slow under load and was not finished when this Case was posted. An earlier attempt was cut short by two concurrent cargo runs I started and then stopped.
- component and e2e: n/a: no UI or separate process rung is claimed in the Outcome.

### Positive + Pluto Witness
- Positive: the new test checks that a fact naming Billing under only the other topic is refused with the node id and acknowledge_similar; that a fact listing both topics, or acknowledged, queues; that Billings does not name Billing; that a restatement is pointed at CLAIM_ADD; and that Tags are signed queues. All pass.
- Witnesses not covered by the test: UPDATE and CLAIM_ADD are not exercised by the new test. They are unchanged in the code, but no test pins that. Empty parents with after_proposals on a fact whose text names a graph topic is refused. The hint asks for parents, which is acceptable but not tested.
- Unicode: names_phrase slices only on char boundaries and uses is_alphanumeric. Reading the code, no panic path found. Not run.

### Advisory Notes
- Add a test that CLAIM_ADD under the restated fact queues, and that an UPDATE is not refused by the new guards.
- Timing: the 25s bound loosens the pockets test. The embed client's connect and read timeouts are 2s, so a real hold should still fail well under 25s. Acceptable.
- Live resource hygiene: several memb.exe processes from 12/10 and 12/11 (mcp servers, daemon, embed-service) remain alive. They do not come from this diff, but they are relevant to shutdown cleanup.

### Checkpoint verification
- Diff reviewed against the ticket file list; Cargo.toml, Cargo.lock and the package manifests all carry 0.48.0 only.
- Execution log A1 to A4 claims are each backed by a test that I re-ran and that passed.
- Remaining before a verdict: the full workspace run to its final summary, with memb-store's known flake noted as outside this diff.
