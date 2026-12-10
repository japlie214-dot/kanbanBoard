---
id: C121
title: "T079 QA: quoted node ids, skipped reasons (0.33.1)"
kind: qa
author: kb-qa
created_at: "2026-12-07T05:36:21Z"
updated_at: "2026-12-07T05:36:21Z"
tickets:
  - "memberberries/release/T079"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T079\": \"Accept quoted node ids from the curator model, show skips (0.33.1)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T05:36:21Z)
## Ponytail Diff
- backend.rs: unquote_ids runs before the strict parse and only on the six id places; stored action_json holds numbers. why_not_an_action uses fixed sentences and at most a 24-character clipped field name. parse_response is a thin wrapper over parse_response_with_reasons.
- Prepare-failure reasons come from Proposal::prepare and Draft::validate (memb-core): every message is a fixed sentence, a numeric limit, or the Debug name of the fixed Form enum. No model text reaches the log; the line is also cut to 80 characters with control characters removed.
- Fix since the first pass: the extra "items beyond the first 16" skip entry is gone. Items after the 16th are neither read nor counted, as before 0.33.1. Checked in code and by a new 20-item unit case asserting exactly 16 skips. CHANGELOG 0.33.1 and wiki/Operations.md say the same.
- Overflow block removed; no unrelated scope drift found.

## Testing Ladder
- unit: cargo test -p memb-curator -> 31 passed (includes the 20-item overflow case and the quoted-id unit test).
- integration: cargo test -p memb --test curate quoted_node_ids -> 1 passed (2 quoted ids accepted, 9 skips with reasons, stored proposal holds numbers).
- bin: cargo test -p memb --bin memb -> 97 passed (first pass; not rerun for the overflow fix, which touches only memb-curator).
- lint: cargo clippy --workspace --all-targets --locked -- -D warnings -> clean.
- component / e2e: n/a: the ticket's Prove list does not include them; no real-model run per brief.
- Full workspace test: not run, per brief.

## Positive + Pluto Witness
- Positive: quoted parents, old_id, id, migrate_to_topic_id, patch.parents, patch.edges[].to with digit strings are accepted and stored as numbers.
- Negative witnesses: " 3", "3 ", "-3", "+3", "3.0", "x", "", "0x3", fullwidth digit, u64 max+1, 23-digit value all refused with the fixed reason. A 60-character field name with ESC is clipped to 24 plain characters. Items after the 16th are not counted.

## Advisory Notes
- Test-fidelity: the quoted-id integration test runs through the real curate command with a stub reply; no captured model fixture. Acceptable per brief (no real-model test needed).
- No Test-Fidelity failures found.

Verdict: PASS
