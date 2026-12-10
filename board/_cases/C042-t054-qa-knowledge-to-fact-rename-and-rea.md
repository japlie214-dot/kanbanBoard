---
id: C042
title: "T054 QA: knowledge to fact rename and real validation messages"
kind: qa
author: kb-qa
created_at: "2026-12-01T05:01:37Z"
updated_at: "2026-12-01T05:01:37Z"
tickets:
  - "memberberries/release/T054"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T054\": \"Rename note kind `knowledge` to `fact` (old name still accepted) and show the real validation message instead of the generic error\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T05:01:37Z)
## Ponytail Diff
Mechanical rename (Kind::Knowledge to Kind::Fact, Counts.facts with alias on read, mirror fact-<id>, curator prompt, viewer, docs, corpus). Compatibility is a serde rename plus alias on Kind (memb-core/src/lib.rs:17-20): reads accept both names, writes emit only fact. public_error gains one validation_hint function that returns fixed sentences only, never input text. No validation, error handling or security check removed; credential arm unchanged.

## Testing Ladder
- unit: memb-core kind test reads a literal pre-0.19.0 note JSON with "knowledge" and rewrites it as "fact"; "fakt" is refused.
- integration: memb-store test rewrites the stored fact bytes to "kind":"knowledge" in redb, reopens, searches, counts, expands, updates, and asserts no "knowledge" remains in the raw JSON.
- component: memb stdio test covers schema enum, fact and knowledge tool input both stored as fact, six parent mistakes with real sentences, long title/desc, oversized properties.
- e2e: python -I scripts/smoke-packages.py PASS (hooks ok x3, agy plugin validate --strict ok, three packaged binaries share memory over stdio).
- cargo test --workspace --locked --offline --no-fail-fast: EXIT 0, 27 binaries, 217 passed, 0 failed (includes T055 tests in the same tree).

## Positive + Pluto Witness
Positive: fact and knowledge input store fact; old stored JSON reads; mirror writes fact-2.md. Negative: fact or claim without parents, wrong parent kinds, missing parent 9999, too-long title/desc, too-large properties each return their fixed sentence, not the catch-all.

## Advisory Notes
1. The counts key in list/snapshot tool output changed from knowledge to facts. CHANGELOG says tool results in general; naming the key would be more precise.
2. memb-v1.0-complete-ikea-kit/ (tracked, unchanged, outside the diff) still uses knowledge in an old archive snapshot. Not a live code path.
3. Mirror refuses to overwrite; the caveat is documented in wiki/Memory.md and the CHANGELOG.
4. Not verified (per ticket): no live host session has seen the new tool text; real user store not opened; daemon and installed exe untouched.

Verdict: PASS. Evidence: C:\Users\10102721\AppData\Local\Temp\claude\7d2c6ccaaa8acb7d\f8ba1189-4cb2-4be4-9056-b66fd818af3e\scratchpad\t054-qa-evidence.md
