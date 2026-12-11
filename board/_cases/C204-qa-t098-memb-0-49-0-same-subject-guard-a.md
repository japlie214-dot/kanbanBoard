---
id: C204
title: "QA T098: memb 0.49.0 same-subject guard and curator prompt rules"
kind: qa
author: kb-qa
created_at: "2026-12-11T05:18:00Z"
updated_at: "2026-12-11T05:18:00Z"
tickets:
  - "memberberries/release/T098"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T098\": \"Version 0.49.0: curator pointed at claims and missing topic links\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-11T05:18:00Z)
## Ponytail Diff
- curator_mcp.rs: lead_words (first two significant words of the new title) and same_subject OR-ed into the 0.48.0 share check. Minimal; no validation removed. Match is "both words anywhere in an existing title", not "opens with" (advisory).
- agentic.rs: two prompt bullets (UPDATE patch.parents; claim for dates/reviews/audits/sources) plus two test assertions.
- curator_server.rs: one new test through the real propose path.
- Version files: only 0.48.0 to 0.49.0. No protocol, store or budget change. No scope drift found.

## Testing Ladder
- unit: `cargo test -p memb-curator` 39 passed, 0 failed.
- integration: `cargo test -p memb --test curator_server` 8 passed, 0 failed, 1 ignored (real-model test, not run: quota).
- e2e / component: n/a: real-model run E is recorded in evidence only, not re-run.
- workspace (ticket Prove): `cargo test --workspace --no-fail-fast` EXIT=0, no failures. Known memb-store flake did not fire.
- temporary edge tests (scratch copy, deleted afterwards): 3 passed (short titles pass; unicode subject refused and names the fact; existing fact under 3 words not matched).

## Positive + Pluto Witness
- Positive: unrelated title accepted; CLAIM_ADD under the subject accepted; acknowledge_similar accepted; UPDATE with patch.parents accepted.
- Witness: "Vault service passed its June audit" refused naming fact vault and CLAIM_ADD with parents [vault].

## Evidence numbers
- Run E table sums to 44; strict 32, lenient 34. Run D strict 30, lenient 33. C8 2 of 3. 0.35.0 totals 32/33/33 match the CHANGELOG.
- Run F invalid (quota), not shipped, not used in any claim.

## Advisory Notes
1. CHANGELOG says claims went "from 0 of 3 (0.35.0 and 0.48.0)"; evidence Reading says "0 of 9 across three runs". Reconcile wording.
2. CHANGELOG says chatter's 0.48.0 clean result "was luck". At N=1 this is unsupported; prefer "not reproducible at N=1".
3. Ticket Outcome says the title "opens with the subject" of an existing fact; code matches the two words anywhere in the existing title. CHANGELOG wording is accurate.
4. Prompt effect is evidenced only by the real-model run; the agentic.rs test is a string-presence check.

Honesty: CHANGELOG states multi-topic and chatter are not fixed, the claim rule over-reached twice, and run F was not shipped. All consistent with the evidence file.

Verdict: PASS
