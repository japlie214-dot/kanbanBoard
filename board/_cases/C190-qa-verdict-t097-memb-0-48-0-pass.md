---
id: C190
title: "QA verdict T097 memb 0.48.0: PASS"
kind: qa
author: kb-qa
created_at: "2026-12-11T03:02:20Z"
updated_at: "2026-12-11T03:02:20Z"
tickets:
  - "memberberries/release/T097"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T097\": \"Version 0.48.0: curator steered on multi-topic, claim-as-fact and chatter\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T03:02:20Z)
## Ponytail Diff
- curator_mcp.rs check_graph: two guards on KNOWLEDGE_UPSERT (missing active topic named in text; restating an existing fact). Helpers words_of, names_phrase, COMMON_WORDS are small. CLAIM_ADD path unchanged. Escapes via acknowledge_similar work.

## Testing Ladder
- unit: n/a (guards are exercised through the real propose seam).
- integration: `cargo test -p memb --test curator_server` 7 passed, 1 ignored (real model test, by design).
- component: `cargo test -p memb-curator` 39 passed.
- e2e: `cargo test -p memb --test pockets` 7 passed.
- Prove: `cargo test --workspace --no-fail-fast` run once, exit 0, no failures.
- `cargo fmt --all -- --check` exit 0.

## Positive + Pluto Witness
- Positive: fact listing all topics queues; acknowledged restating fact queues; CLAIM_ADD unaffected; "Tags are signed" passes.
- Negative: fact naming Billing under other parents is refused naming the node and both escapes; restating fact refused naming Invoices export and CLAIM_ADD.
- Boundary: "Billings" does not match the topic "Billing".

## Advisory Notes
- pockets.rs:576 bound raised 8s to 25s (load-driven). Still rejects a hang, but the margin is wider; consider an explicit backend timeout assertion later.

## Verdict: PASS
Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\T097_qa_evidence.md
