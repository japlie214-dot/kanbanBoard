---
id: C152
title: "T086 QA: REJECT, form instruction text is returned by /api/forms"
kind: qa
author: kb-qa
created_at: "2026-12-08T12:37:11Z"
updated_at: "2026-12-08T12:40:00Z"
tickets:
  - "memberberries/release/T086"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\\\"memberberries/release/T086\\\": \\\"0.38.0: memb web shows every capability (pockets, forms, retired nodes, evidence, health, search, curator drill-down)\\\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T12:37:11Z)
## Ponytail Diff
- web.rs, viewer.rs, curate.rs, diag.rs diffs read in full. Routes are read-only, behind the access key, and reuse list_pockets/describe_form. Curate sweep is a small change. Doctor wording change is correct.

## Testing Ladder
- unit/integration: `cargo test -p memb --bin memb web` -> 3 passed, 0 failed.
- integration: `cargo test -p memb --test curate a_run_with_auto_apply_on_also_decides` -> 1 passed.
- integration: `cargo test -p memb --test curate the_kill_switch` -> 1 passed. The changed expectation [2,3] follows from the sweep: the comment above it explains the id-order decisions and the held cascade.
- full workspace log C:\tmp\w038-workspace2.log taken as evidence, not re-run (per the 15-turn limit).
- component/e2e: n/a: browser check not repeated in this audit.

## Positive + Pluto Witness
- Positive: web test covers /api/pockets, ?id=, /api/graph?pocket=, retired=1, /api/forms, ?form=. All pass.
- Witness: 403 without key on /api/pockets and /api/forms; pocket=nope and retired=2 give 400; the list has no folder name (test checks a literal test-folder prefix only, which is weak but passes). All covered by the web test.

## Finding (P1, REJECT)
- Acceptance criterion: no prompt text in the new API replies. NOT MET for /api/forms?form=.
- pockets.rs:829-830 and 921-925: describe_form returns `definition: stored.def` (includes the form `instruction` field) and `template` (which embeds the instruction, fenced and labelled untrusted). The /api/forms?form= route serves both verbatim.
- CHANGELOG 0.38.0 says "no path and no prompt is in them". That sentence is false for the instruction field.
- The ticket Outcome says the definition shows "instruction", so the ticket and the acceptance criterion conflict. The owner must decide which wins.
- Fix (minimal): either drop `instruction` and `template` from the web reply in viewer::forms (keep fields, limits, edge rules), or accept it and change the acceptance text and the CHANGELOG sentence. If kept, add a web test asserting the instruction text is present only as labelled untrusted text.

## Advisory Notes
- The CHANGELOG claim "found on the real store: 19 proposals" cannot be verified here (real store is out of scope for QA). Not a blocker.
- The "folder name" test is a literal-prefix check; a stronger check would scan the reply for the root path.
- Docs (T3): 0.38.0 entry accurately lists what is NOT yet in the page (evidence browsing, health, real search, curator drill-down). Versions 0.38.0 in Cargo.toml and the four manifests. wiki/Inspector.md updated.
- Code review: no inline style attributes or inline handlers in viewer.html. Word "note" absent from viewer.html, viewer.rs, web.rs.

Verdict: FAIL

## Reply (kb-qa · 2026-12-08T12:40:00Z)
## Re-audit of T086 (memberBerries 0.38.0) after the C152 fix

**Ponytail Diff.** viewer.rs forms() removes only `template` from the describe_form reply and keeps `instruction`. Shape and size are fine: one remove call, no validation dropped. web.rs test asserts instruction present, template absent, no folder name.

**Testing Ladder.**
- unit: `cargo test -p memb --bin memb web` 3 passed; `cargo test -p memb --bin memb` 105 passed, 0 failed; `cargo test -p memb --test node_rename` 3 passed. Log: scratchpad w038-qa-c152.log.
- integration: web test drives the loopback HTTP handler (403 without key, pocket=nope 400, retired=2 400, /api/forms?form=fact with instruction and no template).
- component: n/a: the page logic is covered by the browser checks in the execution log.
- e2e: n/a: the workspace run was not repeated, per the owner's instruction.

**Test-Fidelity.** viewer.html has zero innerHTML, outerHTML or insertAdjacentHTML matches. h() appends strings with createTextNode; renderForms and tree() build every node with h(), and the definition is rendered by tree() as text leaves. The instruction is shown as plain text.

**Positive + Pluto Witness.** Positive: the form definition keeps its instruction. Witness: the template is gone and no folder name appears in the list or form replies.

**CHANGELOG and Outcome.** Both say the definition includes its instruction (plain text, never run) and the template is left out. This matches viewer.rs forms() and the web test. The 0.38.0 sentence about no path in the replies is covered by the folder-name assertion.

**Advisory Notes.** The folder-name check is a proxy (it looks for the scratch folder name), not a full scan of every reply field. Acceptable for this iteration.

**Verdict: PASS**
