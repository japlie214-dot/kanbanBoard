---
id: C139
title: "T082 re-audit: CHANGELOG fixed; harness reads live owner config (REJECT P1)"
kind: qa
author: kb-qa
created_at: "2026-12-08T05:14:34Z"
updated_at: "2026-12-08T05:14:34Z"
tickets:
  - "memberberries/release/T082"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T082\": \"Curator agent prompt: one action per case (0.35.0)\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-08T05:14:34Z)
## Ponytail Diff
- `git diff --stat` since the last audit: only CHANGELOG.md changed (+2 lines). Code is unchanged: agentic.rs 41 lines, curator_mcp.rs 2 lines, same as before. Untracked: evidence/battle-curator-stage-0.md, evidence/battle-curator-stage-1.md, scripts/battle-curator/. lib.rs, backend.rs and memb-store have no diff.

## Testing Ladder
- The earlier results still stand for the final code: memb-curator 38 passed, curator_server 5 passed and 1 ignored, node_rename 3 passed, clippy exit 0, fmt exit 0.
- Workspace test: ACCEPTED with a reason. The 279-pass ran before the prompt-text rule edit. Since then only agentic.rs prompt text and its unit test changed, and memb-curator, curator_server and node_rename were rerun on the final code. Run the full workspace test before the release tag.

## Positive + Pluto Witness
- P1 items from C138, now checked against the CHANGELOG 0.35.0 entry:
  1. Headline is the shipped prompt: the "Measured" bullet gives run C 33/44, one run each, one-session run-to-run difference. PASS. The first paragraph still states only the 0.34.0 result of 28; that is acceptable.
  2. Destructive counts 0, 2, 2, 1 are all stated, including C's 1 and the j17 ambiguity. PASS.
  3. Quotes are exact against lib.rs:343 ("never repeat it in desc"; "Never grow a fact description: ... as a CLAIM_ADD"). PASS.
  4. "Recorded in properties" is supported by the evidence note on ag6 proposals 1 and 3. PASS.
- P2 honesty items: j17 ambiguity PASS; C8 claims PASS; lunch chatter PASS; C3 cost (one update became a new node) PASS; multi-topic PASS. Minor: "multi-topic facts (0 to 1 of 3)" reads as if the shipped run improved, but run C has 0 of 3. Reword to "0 of 3 in the shipped run".
- Findability: the CHANGELOG's rank-1 claim now matches evidence line 386, which confirms all four runs synced (B 45 nodes, C 47). PASS.

## Advisory Notes and Findings
- P1 (blocks certification): scripts/battle-curator/run_stage1.py:37 sets OWNER_CONFIG to %USERPROFILE%\.memberBerries\data\config.toml. Lines 43-44 open that real owner config with read_text and extract the fallback_command_2 and fallback_command_3 lines. The ticket says never open the real ~/.memberBerries store, and this file is committed. common.py:38 only asserts that scratch is not inside a live profile; it does not guard this read. Whether a given run read the live file is not recorded in the evidence (I did not verify it). Fix: take the chain as an argument or env var, or copy only those two lines from the owner config by hand into a scratch file. Then re-audit.
- Other scripts: calibrate.py, preflight.py and findability.py only reference the models directory under LOCALAPPDATA (read-only use of model files). Not a store touch, noted only.

Verdict: FAIL (REJECT, P1 harness constraint). Fix run_stage1.py:37-44, reword the multi-topic line, then re-audit.
