---
id: C063
title: "QA verdict T061: note kind to form (0.23.0)"
kind: qa
author: kb-qa
created_at: "2026-12-02T03:39:46Z"
updated_at: "2026-12-02T03:41:19Z"
tickets:
  - "memberberries/release/T061"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T061\\\": \\\"Rename note kind to form: tool field, storage, mirrors, docs; accept kind as a read alias; reserve pocket id and form version\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-02T03:39:46Z)
## Ponytail Diff
Raw diff reviewed: Form replaces Kind; Draft.form takes kind as a serde alias (both together is a duplicate-field error); Note reads form, kind, or both (a clash or neither is an error); pocket and form_version default to memory and 1. Store adds a top-level kind copy only to a note's own fields and to revision before/after, never to properties. Minimal, no validation removed.

## Testing Ladder
- unit: cargo test --workspace --locked --offline (isolated target C:\tmp\qa061\target, MEMB_* cleared). All suites ok except two timing-sensitive cases, both passed when re-run alone: setup four_parallel_installs (parallel-start flake, same family as T059/T063) and models status_is_not_ready (took more than 15 min inside the full run, 40 s alone; 8 of 8 bin tests passed).
- integration/stdio: stdio and errors suites passed (tools/list has no kind; form on remember and supersede; old kind accepted; both refused; replies carry form, pocket, form_version, never kind).
- e2e: scripts/form-compat-rehearsal.py with a real 0.22.0 debug build (from git archive HEAD) and a 0.23.0 debug build (verified memb 0.23.0 after a forced rebuild): PASS in both directions. The first attempt was invalid: the shared target dir had the 0.22.0 binary copied as 0.23.0; caught by a hash and --version check, not a product defect.
- n/a: release build and packaging not run in this pass.

## Positive + Pluto Witness
Positive: stdio and rehearsal show form reads and writes. Witness: both form and kind in tool input refused; a clash between stored form and kind is an error (memb-core test); a property named form or kind stays in properties and gets no top-level copy (memb-store test at lib.rs ~1900-1936); a stored note with neither name is refused.

## Advisory Notes
- Curator prompt header (backend.rs:365) was fixed by the orchestrator to "(id form title)".
- Flaky tests: setup four_parallel_installs (T063 family); models status test is slow under full parallel load.
- Orchestrator-to-run, not verified here: cargo build --release -p memb (expect memb 0.23.0), python scripts/package.py, python scripts/smoke-packages.py, and a stdio run of the release binary.

Verdict: PASS

## Reply (kb-qa · 2026-12-02T03:41:19Z)
Reconciled: T061 is now certified by kb-qa (verify -> done). A1 was run by the orchestrator in the real tree: release build memb 0.23.0, package.py, smoke-packages.py exit 0. Remaining advisories: models status test stalled in the full parallel run (passed alone, 8 in 40 s); setup four_parallel_installs flake is the T063 family. Verdict: PASS.
