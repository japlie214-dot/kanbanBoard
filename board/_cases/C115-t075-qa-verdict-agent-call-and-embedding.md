---
id: C115
title: "T075 QA verdict: agent-call and embedding log"
kind: qa
author: kb-qa
created_at: "2026-12-07T02:26:49Z"
updated_at: "2026-12-07T02:26:49Z"
tickets:
  - "memberberries/release/T075"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T075\": \"Agent-call and embedding log (0.31.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-07T02:26:49Z)
## Ponytail Diff
Minimal shape: run_with_info wraps run_inner, CallInfo holds only named fields, record_call is best effort. Quota, fallback and error paths unchanged.

## Testing Ladder
- unit: memb-curator call_info 1 passed; memb --bin curate 9 passed.
- integration: memb --test curate 7 passed, 3 ignored.
- e2e (real models, reported by coordinator, temp profiles): real_agy_defers, real_agy_summarizes, real_codex_summarizes 3 passed.
- clippy --workspace --all-targets -D warnings: clean.
- Full workspace: implementer log shows 48 passing blocks, 0 failed, still running and started before the fixes; not used as evidence for the fixes.

## Positive + Pluto Witness
- Positive: call_info test reads agy stream and codex header; curate log test writes jsonl and kept copy.
- Witness: echoed `session id: FAKE` after the user line is ignored; jsonl holds no prompt or reply text; quota skip writes a record with no copy; MEMB_NO_CALL_TRANSCRIPTS=1 writes no copy and memb_copy is null.

## Advisory Notes
- The 60-file prune is correct by reading the code; no test covers it.
- If codex stderr has no `user` line, echoed model or session text can reach log fields (log fields only, no control flow).

Verdict: PASS
