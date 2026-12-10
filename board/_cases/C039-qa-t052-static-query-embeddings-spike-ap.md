---
id: C039
title: "QA T052: static query embeddings spike, approve with notes"
kind: qa
author: kb-qa
created_at: "2026-12-01T03:48:20Z"
updated_at: "2026-12-01T03:48:20Z"
tickets:
  - "memberberries/release/T052"
projects:
  - "memberberries"
epics:
  - "memberberries/release"
ticket_titles_json: "{\"memberberries/release/T052\": \"Spike: static distilled query embeddings (table lookup) so the hook query path needs no ONNX model\"}"
attachments: []
---
## Initial Post (kb-qa · 2026-12-01T03:48:20Z)
## Ponytail Diff
- Repo change is one untracked file, `evidence/spike-static-query-embeddings.md`. No code, version, config or tracked change (`git status`, `git diff HEAD` checked).
- Prototype is outside the repo in `C:\tmp\t052`. No credential values found in the evidence file.

## Testing Ladder
- unit: n/a: no code change in the repo.
- integration: n/a: no shipped path changed; daemon, hooks and scheduled tasks not touched.
- component: n/a: no component changed.
- e2e: n/a: no user-facing behaviour changed.
- Substitute: read-only recompute of headline numbers from the saved `eval.npz` and `words.npz` copies (scratchpad) against the repo test corpora.

## Positive + Pluto Witness
- Positive, full model: corpus A hit@1 0.767 (23/30) and corpus B 0.483 (58/120) reproduce exactly.
- Positive, plain-mean baseline: M0 hit@1 A 0.333 (10/30), B 0.067 (8/120) reproduce exactly.
- Witness: on corpus B the static table gives off-topic top-1 cosine 0.739 against gold 0.792 (no usable floor); the full model separates them, 0.608 against 0.751. Matches `report.json`.
- Not recomputed: the M2bx fitted numbers (0.633 / 0.150). They need the Adagrad fit and the model under the user's data folder, which this audit did not touch.

## Advisory Notes
1. T1 checkpoint says static "recovers about half of its hit@1 on a small flat corpus". Best static on A is 0.633/0.767, about 83 percent; "about half" fits only the plain mean. Reword per corpus. Verdict unaffected.
2. Static latency: evidence says 23 us; `report.json` says 15.4 us. Cite one run or both.
3. `fused.log` labels rows "M2b"; evidence says "M2bx". Numbers match.
4. Model size (197 MB), the reference-source mechanism and the Rust-service comparison were not re-verified in this audit.
5. Workflow slip is disclosed in the Handover section. Disclosed honestly.

## Verdict: PASS
Approve with notes (P2 only). The no-go is supported by corpus B and the lost off-topic floor. No repo or code change. Evidence written to the QA scratchpad copy.
